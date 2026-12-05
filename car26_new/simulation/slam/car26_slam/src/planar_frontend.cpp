// Purpose: filter known body returns, aid lidar yaw with single-axis gyro, verify blue-zone initialization and gate x/y/yaw output.
#include "car26_slam/planar_core.hpp"
#include "car26_slam/msg/gyro_sample.hpp"
#include <geometry_msgs/msg/pose_stamped.hpp>
#include <geometry_msgs/msg/vector3.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/laser_scan.hpp>
#include <std_msgs/msg/int8.hpp>
#include <std_msgs/msg/string.hpp>
#include <functional>
#include <memory>
#include <sstream>
using car26::Pose;
using car26::Point;
class PlanarFrontend : public rclcpp::Node {
 public:
  // Create runtime parameters and subscriptions; no serial device or simulator ground truth is opened.
  PlanarFrontend():Node("car26_planar_frontend") {
    cls_=declare_parameter<int>("start_class",0);
    if(cls_<0 || cls_>2) throw std::runtime_error("start_class must be 0, 1, or 2");
    start_ready_=cls_!=0;
    start_wait_=declare_parameter<double>("start_message_wait_s",1.0);
    confirmed_=declare_parameter<bool>("anchor_geometry_confirmed",false);
    instantaneous_=declare_parameter<bool>("instantaneous_sim_scan",true);
    auto e=declare_parameter<std::vector<double>>("laser_extrinsic",{.1058135619,-.0232093486,.0176185261});
    if(e.size()!=3) throw std::runtime_error("laser_extrinsic requires x/y/z");
    extrinsic_={e[0],e[1],0};
    auto a=declare_parameter<std::vector<double>>("board_endpoints",{2.3985,1.0515,2.3985,1.3485});
    if(a.size()!=4) throw std::runtime_error("board_endpoints requires x1/y1/x2/y2");
    a_={a[0],a[1]}; b_={a[2],a[3]};
    self_=declare_parameter<std::vector<double>>("self_ranges",std::vector<double>{});
    max_age_=declare_parameter<double>("maximum_pose_age_s",.35);
    near_range_=declare_parameter<double>("maximum_precise_anchor_range_m",1.2);
    scan_pub_=create_publisher<sensor_msgs::msg::LaserScan>("/slam/scan",10);
    local_pub_=create_publisher<geometry_msgs::msg::PoseStamped>("/slam/local_pose",10);
    field_pub_=create_publisher<geometry_msgs::msg::PoseStamped>("/slam/field_pose",10);
    packet_pub_=create_publisher<geometry_msgs::msg::Vector3>("/car26/pose_xy_yaw",10);
    state_pub_=create_publisher<std_msgs::msg::String>("/slam/status",10);
    scan_sub_=create_subscription<sensor_msgs::msg::LaserScan>("/scan",rclcpp::SensorDataQoS(),
      std::bind(&PlanarFrontend::scan,this,std::placeholders::_1));
    gyro_sub_=create_subscription<car26_slam::msg::GyroSample>("/gyro/z",rclcpp::SensorDataQoS(),
      std::bind(&PlanarFrontend::gyro,this,std::placeholders::_1));
    pose_sub_=create_subscription<geometry_msgs::msg::PoseStamped>("/tracked_pose",10,
      std::bind(&PlanarFrontend::pose,this,std::placeholders::_1));
    start_sub_=create_subscription<std_msgs::msg::Int8>("/car26/start_class",10,
      std::bind(&PlanarFrontend::start_class,this,std::placeholders::_1));
    timer_=create_wall_timer(std::chrono::milliseconds(20),std::bind(&PlanarFrontend::publish,this));
    RCLCPP_INFO(get_logger(),"SLAM active; field packets gated until verified anchor initialization. No serial connection.");
  }
 private:
  // Consume class 0/1/2 from the lower controller; class changes invalidate any previous field alignment.
  void start_class(const std_msgs::msg::Int8::SharedPtr m) {
    if(m->data<0 || m->data>2) { RCLCPP_WARN(get_logger(),"Rejected invalid start class"); return; }
    if(cls_!=m->data) { cls_=m->data; initialized_=false; pending_=false; initializer_.reset(); }
    start_ready_=true;
  }
  // Consume normalized single-axis message m; its hardware adapter must supply calibrated body-Z signs and timestamps.
  void gyro(const car26_slam::msg::GyroSample::SharedPtr m) {
    const double t=rclcpp::Time(m->header.stamp).seconds();
    if(m->header.frame_id!="base_link") { RCLCPP_WARN_ONCE(get_logger(),"Gyro frame must be calibrated base_link; sample ignored"); return; }
    if(gyro_.add(t,m->yaw_rad,m->angular_velocity_rad_s,m->yaw_valid,m->rate_valid)) gyro_stamp_=t;
  }
  // Filter body-only returns from scan m; extract bounded full-board clusters for initialization and forward real measurements.
  void scan(const sensor_msgs::msg::LaserScan::SharedPtr m) {
    if(m->header.frame_id!="laser") { RCLCPP_ERROR_ONCE(get_logger(),"Expected laser frame; refusing scan"); return; }
    if(!self_.empty() && self_.size()!=m->ranges.size()) { RCLCPP_ERROR_ONCE(get_logger(),"Robot ray mask size mismatch; refusing scan"); return; }
    // The mask was computed in the ROS C1 angular convention; never apply it to a differently ordered scan.
    const double expected=m->ranges.empty()?0:2*car26::pi/m->ranges.size();
    if(m->ranges.empty() || std::abs(m->angle_min+car26::pi)>0.001 || std::abs(m->angle_increment-expected)>0.0001) {
      RCLCPP_ERROR_ONCE(get_logger(),"Expected full-circle CCW C1 ray convention; refusing scan"); return;
    }
    auto clean=*m;
    if(instantaneous_) clean.time_increment=0;  // Gazebo GPU scan is simultaneous; real scans retain their measured timing.
    scan_stamp_=rclcpp::Time(m->header.stamp).seconds();
    if(first_scan_stamp_<0) first_scan_stamp_=scan_stamp_;
    if(!start_ready_ && scan_stamp_-first_scan_stamp_>=start_wait_) start_ready_=true;
    std::vector<std::vector<Point>> clusters; std::vector<Point> cluster;
    std::vector<Point> all; bool sectors[4]={false,false,false,false};
    // Finalize a contiguous candidate cluster, requiring both adjacent angular samples to terminate it.
    bool touches_seam=false;
    auto finish=[&]() {
      bool near=true;for(auto p:cluster) near=near && std::hypot(p.x,p.y)<=1.6;
      if(cluster.size()>=5 && near && !touches_seam) clusters.push_back(cluster);
      cluster.clear();touches_seam=false;
    };
    for(size_t i=0;i<clean.ranges.size();++i) {
      double r=clean.ranges[i];
      if(!self_.empty() && self_[i]>0 && std::isfinite(r) && std::abs(r-self_[i])<0.015) {
        clean.ranges[i]=std::numeric_limits<float>::infinity(); r=clean.ranges[i];
      }
      const double angle=clean.angle_min+i*clean.angle_increment;
      const bool valid=std::isfinite(r) && r>=clean.range_min && r<=std::min(4.,double(clean.range_max));
      if(valid) {
        Point p{r*std::cos(angle),r*std::sin(angle)}; all.push_back(p); sectors[std::min(size_t(3),i*4/clean.ranges.size())]=true;
        if(!cluster.empty() && std::hypot(p.x-cluster.back().x,p.y-cluster.back().y)>0.06) finish();
        // Clusters crossing the -pi/pi seam are deliberately rejected rather than treating truncated ends as full board edges.
        if(cluster.empty()) touches_seam=i==0;
        cluster.push_back(p);
      } else { finish(); }
    }
    // The final cluster lacks a terminating observation; do not offer it to the initializer.
    int sector_count=0; for(bool s:sectors) sector_count+=s;
    double mx=0,my=0,cxx=0,cyy=0,cxy=0;
    for(auto p:all) { mx+=p.x;my+=p.y; }
    if(!all.empty()) { mx/=all.size(); my/=all.size(); }
    for(auto p:all) { cxx+=(p.x-mx)*(p.x-mx);cyy+=(p.y-my)*(p.y-my);cxy+=(p.x-mx)*(p.y-my); }
    const double minor=all.empty()?0:(cxx+cyy-std::hypot(cxx-cyy,2*cxy))/(2*all.size());
    geometry_ok_=all.size()>=20 && sector_count>=2 && minor>0.0004;
    if(!initialized_ && start_ready_) {
      std::vector<Pose> candidates;
      for(const auto& c:clusters) {
        auto found=car26::board_candidates(c,a_,b_,extrinsic_,cls_);
        candidates.insert(candidates.end(),found.begin(),found.end());
      }
      auto result=initializer_.update(candidates,confirmed_);
      if(result) { pending_pose_=*result; pending_stamp_=scan_stamp_; pending_=true; }
    }
    // Runtime scene is no longer assumed empty. The first version only accepts the surveyed board
    // near the predicted pose; unknown nearest objects cannot refresh precision or become anchors.
    if(initialized_ && confirmed_ && std::abs(scan_stamp_-pose_stamp_)<0.15) {
      const Pose predicted=car26::compose(alignment_,local_);
      int matches=0;Pose matched;
      for(const auto& c:clusters) {
        const auto mid=c[c.size()/2];
        if(std::hypot(mid.x,mid.y)>near_range_) continue;
        auto found=car26::board_candidates(c,a_,b_,extrinsic_,cls_,.04,false);
        for(auto p:found) if(std::hypot(p.x-predicted.x,p.y-predicted.y)<.08 && std::abs(car26::wrap(p.yaw-predicted.yaw))<.08) { ++matches;matched=p; }
      }
      if(matches==1) { anchor_stamp_=scan_stamp_;anchor_pose_=matched; }
    }
    scan_pub_->publish(clean);
  }
  // Accept a Cartographer body pose m in its local SLAM frame; initialize field alignment only with a time-matched verified board observation.
  void pose(const geometry_msgs::msg::PoseStamped::SharedPtr m) {
    if(m->header.frame_id!="slam_map") return;
    const auto q=m->pose.orientation;
    Pose p{m->pose.position.x,m->pose.position.y,std::atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))};
    const double t=rclcpp::Time(m->header.stamp).seconds();
    if(!std::isfinite(p.x) || !std::isfinite(p.y) || !std::isfinite(p.yaw) || t<=pose_stamp_) return;
    local_=p; pose_stamp_=t;
    if(pending_ && std::abs(t-pending_stamp_)<0.045) {
      alignment_=car26::compose(pending_pose_,car26::inverse(p)); initialized_=true; pending_=false;
      anchor_stamp_=-1;  // A subsequent close board match is required before precision packets are opened.
      RCLCPP_INFO(get_logger(),"Verified field alignment from repeated board observations in blue zone");
    }
  }
  // Format body pose p as a stamped message at time t in frame; yaw is represented as a planar quaternion.
  geometry_msgs::msg::PoseStamped stamped(Pose p, double t, const std::string& frame) {
    geometry_msgs::msg::PoseStamped m; m.header.stamp=rclcpp::Time(int64_t(t*1e9)); m.header.frame_id=frame;
    m.pose.position.x=p.x;m.pose.position.y=p.y;m.pose.orientation.z=std::sin(p.yaw/2);m.pose.orientation.w=std::cos(p.yaw/2);return m;
  }
  // Publish a fresh local estimate and at most one three-value packet per matched scan; gyro never invents translational motion.
  void publish() {
    const double t=now().seconds();
    if(t-last_status_>=0.5) {
      std_msgs::msg::String state; std::ostringstream out;
      out << "{\"field_initialized\":" << (initialized_?"true":"false") << ",\"anchor_geometry_confirmed\":" << (confirmed_?"true":"false")
          << ",\"start_class\":" << cls_ << ",\"start_message_ready\":" << (start_ready_?"true":"false")
          << ",\"scan_geometry_ok\":" << (geometry_ok_?"true":"false")
          << ",\"near_anchor_fresh\":" << (anchor_stamp_>=0 && t-anchor_stamp_<=.5?"true":"false")
          << ",\"gyro_fresh\":" << (gyro_stamp_>0 && t-gyro_stamp_<.05?"true":"false")
          << ",\"pose_age_s\":" << (pose_stamp_>0?t-pose_stamp_:-1) << "}";
      state.data=out.str();state_pub_->publish(state);last_status_=t;
    }
    if(pose_stamp_<=0 || pose_stamp_<=published_stamp_) return;
    Pose p=local_; double stamp=pose_stamp_;
    // Advance orientation only over an actually measured gyro interval, bounded to 50 ms. No absolute gyro zero is assumed.
    if(gyro_stamp_>=pose_stamp_ && gyro_stamp_-pose_stamp_<=.05 && t-gyro_stamp_<.05) {
      auto d=gyro_.delta(pose_stamp_,gyro_stamp_);if(d) { p.yaw=car26::wrap(p.yaw+*d); stamp=gyro_stamp_; }
    }
    if(!car26::output_allowed(true,p,t,pose_stamp_,max_age_)) return;
    published_stamp_=pose_stamp_; local_pub_->publish(stamped(p,stamp,"slam_map"));
    const Pose field=car26::compose(alignment_,p);
    if(!geometry_ok_ || anchor_stamp_<0 || t-anchor_stamp_>.5 || t-scan_stamp_>max_age_ ||
       !car26::output_allowed(initialized_,field,t,pose_stamp_,max_age_)) return;
    // A recent observation alone cannot authorize a later scan-matcher/loop-closure jump.
    if(std::hypot(field.x-anchor_pose_.x,field.y-anchor_pose_.y)>.08 ||
       std::abs(car26::wrap(field.yaw-anchor_pose_.yaw))>.08) return;
    field_pub_->publish(stamped(field,stamp,"race_map"));
    geometry_msgs::msg::Vector3 packet; packet.x=field.x; packet.y=field.y; packet.z=car26::wrap(field.yaw)*180/car26::pi;
    packet_pub_->publish(packet);  // MCU contract: x[m], y[m], yaw[deg CCW], exactly three numeric values.
  }
  int cls_{};bool confirmed_{},instantaneous_{},geometry_ok_{},initialized_{},pending_{},start_ready_{};
  Pose extrinsic_,local_,alignment_,pending_pose_,anchor_pose_;Point a_,b_;
  double max_age_{},start_wait_{},near_range_{},first_scan_stamp_{-1},anchor_stamp_{-1},pose_stamp_{-1},scan_stamp_{-1},gyro_stamp_{-1},published_stamp_{-1},pending_stamp_{},last_status_{-1};
  std::vector<double> self_;car26::GyroBuffer gyro_;car26::Initializer initializer_;
  rclcpp::Publisher<sensor_msgs::msg::LaserScan>::SharedPtr scan_pub_;
  rclcpp::Publisher<geometry_msgs::msg::PoseStamped>::SharedPtr local_pub_,field_pub_;
  rclcpp::Publisher<geometry_msgs::msg::Vector3>::SharedPtr packet_pub_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr state_pub_;
  rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr scan_sub_;
  rclcpp::Subscription<car26_slam::msg::GyroSample>::SharedPtr gyro_sub_;
  rclcpp::Subscription<geometry_msgs::msg::PoseStamped>::SharedPtr pose_sub_;
  rclcpp::Subscription<std_msgs::msg::Int8>::SharedPtr start_sub_;
  rclcpp::TimerBase::SharedPtr timer_;
};
// Start the ROS node using arguments argc/argv; all IO is ROS topics, with no physical controller writes.
int main(int argc,char** argv) { rclcpp::init(argc,argv);rclcpp::spin(std::make_shared<PlanarFrontend>());rclcpp::shutdown();return 0; }
