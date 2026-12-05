// Purpose: fit supported circular arcs and match translation with gyro-fixed yaw.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <unordered_map>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
namespace {
constexpr double pi=3.14159265358979323846;
struct Point { double x,y; };
/* ***
函数名字：three
函数作用：用三个非共线点构造圆，拒绝退化与非有限结果。
参数意义与范围：a、b、c：有限米制平面点；out：接收圆心x/y及正半径的数组。
*** */
bool three(Point a,Point b,Point c,std::array<double,3>& out) {
    b={b.x-a.x,b.y-a.y};c={c.x-a.x,c.y-a.y};
    double d=2*(b.x*c.y-b.y*c.x);
    if(std::abs(d)<1e-10)return false;
    double bb=b.x*b.x+b.y*b.y,cc=c.x*c.x+c.y*c.y;
    double x=(bb*c.y-cc*b.y)/d,y=(b.x*cc-c.x*bb)/d;
    out={a.x+x,a.y+y,std::hypot(x,y)};
    return std::isfinite(out[0])&&std::isfinite(out[1])&&std::isfinite(out[2]);
}
/* ***
函数名字：refine
函数作用：对圆内点求中心化最小二乘修正，避免大坐标下的病态求解。
参数意义与范围：points：至少三个有限米制内点；circle：输入假设并接收修正圆。
*** */
bool refine(const std::vector<Point>& points,std::array<double,3>& circle) {
    double mx=0,my=0;for(auto p:points){mx+=p.x;my+=p.y;}mx/=points.size();my/=points.size();
    double a[3][4]{};
    for(auto p:points){double x=p.x-mx,y=p.y-my,z=x*x+y*y,v[3]={x,y,1};
        for(int i=0;i<3;++i){for(int j=0;j<3;++j)a[i][j]+=v[i]*v[j];a[i][3]+=v[i]*z;}}
    for(int i=0;i<3;++i){int k=i;for(int j=i+1;j<3;++j)if(std::abs(a[j][i])>std::abs(a[k][i]))k=j;
        if(std::abs(a[k][i])<1e-12)return false;
        for(int j=i;j<4;++j)std::swap(a[k][j],a[i][j]);
        double d=a[i][i];for(int j=i;j<4;++j)a[i][j]/=d;
        for(int row=0;row<3;++row)if(row!=i){double f=a[row][i];for(int j=i;j<4;++j)a[row][j]-=f*a[i][j];}}
    double x=a[0][3]/2,y=a[1][3]/2,r2=a[2][3]+x*x+y*y;
    if(!(r2>0)||!std::isfinite(r2))return false;
    circle={mx+x,my+y,std::sqrt(r2)};return true;
}
/* ***
函数名字：key
函数作用：将有符号二维栅格索引编码为无冲突的64位键。
参数意义与范围：x、y：32位有符号栅格索引。
*** */
std::uint64_t key(int x,int y){return(std::uint64_t(std::uint32_t(x))<<32)|std::uint32_t(y);}
}
/* ***
函数名字：car26_circle_fit
函数作用：三点RANSAC加多点支持及圆弧覆盖验证，拒绝直线而不要求特定障碍直径。
参数意义与范围：xy：2*n个米制有限坐标；n：5～8192；iterations：1～256；tolerance：正米数；ratio：0～1内点比例；arc：0～360最小覆盖度；rmin/rmax：正半径宽范围；out：六项输出x/y/半径/内点数/RMS/覆盖度。
*** */
API int car26_circle_fit(const double* xy,int n,int iterations,double tolerance,double ratio,double arc,double rmin,double rmax,double* out) {
    if(!xy||!out||n<5||n>8192||iterations<1||iterations>256||!(tolerance>0)||!(ratio>0&&ratio<=1)||!(arc>0&&arc<=360)||!(rmin>0&&rmax>rmin))return -1;
    if(!std::isfinite(tolerance)||!std::isfinite(ratio)||!std::isfinite(arc)||!std::isfinite(rmin)||!std::isfinite(rmax))return -1;
    for(int i=0;i<2*n;++i)if(!std::isfinite(xy[i])||std::abs(xy[i])>10000)return -1;
    std::vector<Point> best;std::array<double,3> circle{};double best_error=1e100;std::uint32_t seed=0x37ab19u;
    for(int k=0;k<iterations;++k){int ids[3];
        for(int j=0;j<3;++j){seed=1664525u*seed+1013904223u;ids[j]=int(seed%unsigned(n));}
        if(k==0){ids[0]=0;ids[1]=n/2;ids[2]=n-1;}
        std::array<double,3> model;
        if(!three({xy[2*ids[0]],xy[2*ids[0]+1]},{xy[2*ids[1]],xy[2*ids[1]+1]},{xy[2*ids[2]],xy[2*ids[2]+1]},model)||model[2]<rmin||model[2]>rmax)continue;
        std::vector<Point> inliers;double error=0;
        for(int i=0;i<n;++i){double e=std::abs(std::hypot(xy[2*i]-model[0],xy[2*i+1]-model[1])-model[2]);if(e<=tolerance){inliers.push_back({xy[2*i],xy[2*i+1]});error+=e*e;}}
        if(inliers.size()>best.size()||(inliers.size()==best.size()&&error<best_error)){best=inliers;circle=model;best_error=error;}}
    if(best.size()<5||best.size()<std::ceil(n*ratio)||!refine(best,circle)||circle[2]<rmin||circle[2]>rmax)return 0;
    std::vector<double> angles;double error=0,xx=0,yy=0,xy_sum=0,mx=0,my=0;
    for(auto p:best){mx+=p.x;my+=p.y;}mx/=best.size();my/=best.size();
    for(auto p:best){double e=std::hypot(p.x-circle[0],p.y-circle[1])-circle[2];if(std::abs(e)>tolerance)return 0;
        error+=e*e;angles.push_back(std::atan2(p.y-circle[1],p.x-circle[0]));xx+=(p.x-mx)*(p.x-mx);yy+=(p.y-my)*(p.y-my);xy_sum+=(p.x-mx)*(p.y-my);}
    std::sort(angles.begin(),angles.end());double gap=angles.front()+2*pi-angles.back();
    for(size_t i=1;i<angles.size();++i)gap=std::max(gap,angles[i]-angles[i-1]);
    double coverage=(2*pi-gap)*180/pi;
    double line_error=std::max(0.0,(xx+yy-std::hypot(xx-yy,2*xy_sum))/2);
    if(coverage<arc||line_error<1e-10||error>=0.6*line_error)return 0;
    out[0]=circle[0];out[1]=circle[1];out[2]=circle[2];out[3]=double(best.size());out[4]=std::sqrt(error/best.size());out[5]=coverage;return 1;
}
/* ***
函数名字：car26_translation_match
函数作用：在陀螺仪已固定航向后匹配平移，不估计或覆盖航向。
参数意义与范围：current：2*n个已按航向旋转的点；reference：2*m个地图点；n/m：3～8192/3～32768；x/y：上次米制位置；gate：正关联半径；maximum_step：正单帧位移上限；minimum_pairs：至少3；out：x/y/RMS/匹配数，返回1有效、0无解、负数非法输入。
*** */
API int car26_translation_match(const double* current,int n,const double* reference,int m,double x,double y,double gate,double maximum_step,int minimum_pairs,double* out) {
    if(!current||!reference||!out||n<3||n>8192||m<3||m>32768||!(gate>0)||!(maximum_step>0)||minimum_pairs<3||!std::isfinite(x)||!std::isfinite(y))return -1;
    if(!std::isfinite(gate)||!std::isfinite(maximum_step))return -1;
    if(!std::isfinite(gate)||!std::isfinite(maximum_step))return -1;
    for(int i=0;i<2*n;++i)if(!std::isfinite(current[i]))return -1;
    for(int i=0;i<2*m;++i)if(!std::isfinite(reference[i]))return -1;
    std::unordered_map<std::uint64_t,std::vector<Point>> grid;
    for(int i=0;i<m;++i){Point p{reference[2*i],reference[2*i+1]};if(std::abs(p.x/gate)>1e8||std::abs(p.y/gate)>1e8)return -1;grid[key(int(std::floor(p.x/gate)),int(std::floor(p.y/gate)))].push_back(p);}
    double px=x,py=y;int count=0;double error=0;
    for(int iteration=0;iteration<20;++iteration){double dx=0,dy=0,sx=0,sy=0,sxx=0,syy=0,sxy=0;count=0;error=0;
        for(int i=0;i<n;++i){Point p{current[2*i]+px,current[2*i+1]+py};if(std::abs(p.x/gate)>1e8||std::abs(p.y/gate)>1e8)return -1;
            int ix=int(std::floor(p.x/gate)),iy=int(std::floor(p.y/gate));double distance=gate*gate;Point nearest{};bool found=false;
            for(int a=-1;a<=1;++a)for(int b=-1;b<=1;++b){auto entry=grid.find(key(ix+a,iy+b));if(entry==grid.end())continue;
                for(auto q:entry->second){double d=(p.x-q.x)*(p.x-q.x)+(p.y-q.y)*(p.y-q.y);if(d<distance){distance=d;nearest=q;found=true;}}}
            if(found){dx+=nearest.x-p.x;dy+=nearest.y-p.y;error+=distance;++count;sx+=p.x;sy+=p.y;sxx+=p.x*p.x;syy+=p.y*p.y;sxy+=p.x*p.y;}}
        if(count<minimum_pairs)return 0;
        double xx=sxx-sx*sx/count,yy=syy-sy*sy/count,xy=sxy-sx*sy/count;
        if(xx+yy<1e-6||(xx*yy-xy*xy)<0.001*(xx+yy)*(xx+yy))return 0;
        dx/=count;dy/=count;px+=dx;py+=dy;
        if(std::hypot(px-x,py-y)>maximum_step)return 0;
        if(std::hypot(dx,dy)<1e-5)break;
    }
    out[0]=px;out[1]=py;out[2]=std::sqrt(error/count);out[3]=count;return 1;
}
