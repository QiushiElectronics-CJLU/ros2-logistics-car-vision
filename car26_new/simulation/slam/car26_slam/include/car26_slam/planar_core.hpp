// Purpose: testable SE(2), timestamped single-axis rotation and conservative blue-zone anchor initialization.
#pragma once
#include <algorithm>
#include <cmath>
#include <deque>
#include <optional>
#include <vector>

namespace car26 {
constexpr double pi = 3.14159265358979323846;
struct Pose { double x{}, y{}, yaw{}; };
struct Point { double x{}, y{}; };
// Wrap a radian angle a to [-pi, pi].
inline double wrap(double a) { return std::atan2(std::sin(a), std::cos(a)); }
// Compose parent pose a with child pose b; translation units are meters.
inline Pose compose(Pose a, Pose b) {
  return {a.x + std::cos(a.yaw)*b.x - std::sin(a.yaw)*b.y,
          a.y + std::sin(a.yaw)*b.x + std::cos(a.yaw)*b.y, wrap(a.yaw+b.yaw)};
}
// Invert a rigid planar pose p.
inline Pose inverse(Pose p) {
  return {-std::cos(p.yaw)*p.x-std::sin(p.yaw)*p.y,
           std::sin(p.yaw)*p.x-std::cos(p.yaw)*p.y, -p.yaw};
}
// Return whether body pose p lies in allowed blue-zone class cls (0 allows either).
inline bool in_blue(Pose p, int cls) {
  return p.x >= 2.10 && p.x <= 2.40 &&
    (((cls==0 || cls==1) && p.y>=2.10 && p.y<=2.40) ||
     ((cls==0 || cls==2) && p.y>=0 && p.y<=0.30));
}
struct Rotation { double t, angle; };
class GyroBuffer {
 public:
  // Add monotonic sample at t seconds; yaw is a relative angle, rate is rad/s; validity flags select real observations.
  bool add(double t, double yaw, double rate, bool yaw_valid, bool rate_valid) {
    if (!std::isfinite(t) || (!samples.empty() && t<=samples.back().t)) return false;
    yaw_valid = yaw_valid && std::isfinite(yaw); rate_valid = rate_valid && std::isfinite(rate);
    if (!yaw_valid && !rate_valid) return false;
    if (!samples.empty() && t-samples.back().t>0.10) { samples.clear(); have_yaw=false; }
    double angle = samples.empty()?0:samples.back().angle;
    if (yaw_valid && have_yaw) angle += wrap(yaw-last_yaw);
    else if (rate_valid && !samples.empty()) angle += 0.5*(rate+last_rate)*(t-samples.back().t);
    if (yaw_valid) last_yaw=yaw;
    have_yaw=yaw_valid; last_rate=rate_valid?rate:0;
    samples.push_back({t,angle});
    while(samples.size()>2 && t-samples.front().t>5) samples.pop_front();
    return true;
  }
  // Interpolate accumulated relative rotation at time t; reject gaps and unbracketed requests.
  std::optional<double> at(double t) const {
    if(samples.empty() || t<samples.front().t || t>samples.back().t) return {};
    for(size_t i=1;i<samples.size();++i) if(samples[i].t>=t) {
      const auto a=samples[i-1], b=samples[i];
      if(b.t-a.t>0.10) return {};
      return a.angle+(b.angle-a.angle)*(t-a.t)/(b.t-a.t);
    }
    return samples.front().angle;
  }
  // Return relative yaw from a to b seconds only when both times have continuous coverage.
  std::optional<double> delta(double a, double b) const {
    auto x=at(a), y=at(b); if(!x || !y) return {}; return *y-*x;
  }
 private:
  std::deque<Rotation> samples; double last_yaw{},last_rate{}; bool have_yaw{};
};

// Fit a completely observed straight board cluster points; anchor endpoints a,b and laser extrinsic are known calibration.
// Endpoint reversal is evaluated independently; do not infer yaw from a cylinder or partial line.
inline std::vector<Pose> board_candidates(const std::vector<Point>& points, Point a, Point b,
                                         Pose body_laser, int cls, double width_tolerance=0.04,
                                         bool restrict_blue=true) {
  std::vector<Pose> result;
  if(points.size()<5) return result;
  const Point u=points.front(), v=points.back();
  const double dx=v.x-u.x, dy=v.y-u.y, span=std::hypot(dx,dy), expected=std::hypot(b.x-a.x,b.y-a.y);
  if(span<0.10 || std::abs(span-expected)>width_tolerance) return result;
  for(auto p:points) if(std::abs(dx*(p.y-u.y)-dy*(p.x-u.x))/span>0.008) return result;
  for(int reversed=0;reversed<2;++reversed) {
    const Point first=reversed?b:a, second=reversed?a:b;
    const double yaw=wrap(std::atan2(second.y-first.y,second.x-first.x)-std::atan2(dy,dx));
    // Midpoint alignment reduces symmetric endpoint sampling error; width tolerance must be validated against real scans.
    const Pose local_mid{(u.x+v.x)/2,(u.y+v.y)/2,0};
    const Pose global_mid{(a.x+b.x)/2,(a.y+b.y)/2,yaw};
    Pose laser=compose(global_mid,inverse(local_mid));
    Pose body=compose(laser,inverse(body_laser));
    if(!restrict_blue || in_blue(body,cls)) result.push_back(body);
  }
  return result;
}

class Initializer {
 public:
  // Accumulate unique board hypotheses; confirmed geometry and repeated consistent scans are mandatory.
  std::optional<Pose> update(const std::vector<Pose>& candidates, bool geometry_confirmed) {
    if(!geometry_confirmed || candidates.size()!=1) { count=0; return {}; }
    Pose p=candidates.front();
    if(count && (std::hypot(p.x-last.x,p.y-last.y)>0.025 || std::abs(wrap(p.yaw-last.yaw))>0.04)) count=0;
    last=p; ++count;
    if(count<8) return {};
    return p;
  }
  // Reset all startup history after start-class changes or time discontinuities.
  void reset() { count=0; }
 private: Pose last; int count{};
};

// Gate an MCU packet using anchor verification, SLAM freshness and finite coordinates; now and stamp are seconds.
inline bool output_allowed(bool verified, Pose p, double now, double stamp, double max_age) {
  return verified && std::isfinite(p.x) && std::isfinite(p.y) && std::isfinite(p.yaw) &&
    now>=stamp && now-stamp<=max_age;
}
}  // namespace car26
