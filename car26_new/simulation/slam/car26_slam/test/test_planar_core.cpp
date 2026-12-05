// Purpose: independent geometry, gyro discontinuity and field-output gating checks.
#include "car26_slam/planar_core.hpp"
#include <iostream>
#include <stdexcept>
using namespace car26;
// Fail with message label when condition is false; checks remain active in Release builds.
void check(bool condition, const char* label) { if(!condition) throw std::runtime_error(label); }
// Build a synthetic board observation from map endpoints, body pose and nonzero laser extrinsic.
std::vector<Point> observation(Pose body, Pose extrinsic) {
  std::vector<Point> points; Pose inv=inverse(compose(body,extrinsic));
  for(int i=0;i<11;++i) { auto p=compose(inv,{2.3985,1.0515+0.297*i/10,0}); points.push_back({p.x,p.y}); }
  return points;
}
// Run deterministic independent cases; no simulator truth is passed to runtime code.
int main() {
  Pose p{1.2,-0.3,1.4}; auto identity=compose(p,inverse(p));
  check(std::hypot(identity.x,identity.y)<1e-10 && std::abs(identity.yaw)<1e-10,"SE2 inverse");
  GyroBuffer g; g.add(0,179*pi/180,0,true,false); g.add(0.01,-179*pi/180,0,true,false);
  check(std::abs(*g.delta(0,0.01)-2*pi/180)<1e-10,"yaw wrap");
  check(!g.delta(-0.01,0.01),"no extrapolated gyro");
  check(!g.add(0,0,0,true,true),"reject out of order");
  g.add(1,0,0,true,false); check(!g.delta(0,1),"reject gyro gap");
  Pose extrinsic{.10581356,-.02320935,0}, body{2.245,2.25,pi};
  auto points=observation(body,extrinsic);
  auto poses=board_candidates(points,{2.3985,1.0515},{2.3985,1.3485},extrinsic,1);
  check(poses.size()==1,"zone1 unique");
  check(std::hypot(poses[0].x-body.x,poses[0].y-body.y)<1e-8,"body extrinsic recovered");
  auto both=board_candidates(points,{2.3985,1.0515},{2.3985,1.3485},extrinsic,0);
  check(both.size()==1,"field bounds reject endpoint reversal outside field");
  both.push_back({2.245,.15,pi});
  Initializer init;
  for(int i=0;i<10;++i) check(!init.update(poses,false),"unconfirmed geometry cannot initialize");
  for(int i=0;i<7;++i) check(!init.update(poses,true),"require repeated observation");
  check(bool(init.update(poses,true)),"eight consistent frames initialize");
  check(!init.update(both,true),"ambiguous observation withheld");
  points.resize(3); check(board_candidates(points,{2.3985,1.0515},{2.3985,1.3485},extrinsic,1).empty(),"weak cluster rejected");
  check(!output_allowed(false,body,1,1,.3),"unverified field pose withheld");
  check(!output_allowed(true,body,2,1,.3),"stale field pose withheld");
  check(!output_allowed(true,body,.5,1,.3),"future timestamp withheld");
  check(output_allowed(true,body,1.1,1,.3),"fresh verified pose allowed");
  std::cout << "planar core cases passed\n";
}
