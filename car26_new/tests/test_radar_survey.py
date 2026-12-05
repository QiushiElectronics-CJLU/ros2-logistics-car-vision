# Purpose: validate immediate lidar-only obstacle reporting with synthetic field and wire fixtures.
import json
import io
import math
import os
from contextlib import redirect_stdout
from operator import attrgetter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from car26.application import Application
from car26.config import Configuration, load_config
from car26.cli import main
from car26.communication.protocol import obstacle_ids_frame, state_frame
from car26.radar.survey import RadarSurvey, validate_survey
from car26.telemetry import Telemetry
from car26.types import RadarFrame, ScanPoint
from test_application import ROOT


class RadarSurveyTests(unittest.TestCase):
    # ***
    # 函数名字：test_cli_reports_confirmed_field_without_opening_devices
    # 函数作用：核对用户确认的地图及报文参数就绪，检查过程不打开设备。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_cli_reports_confirmed_field_without_opening_devices(self):
        stream=io.StringIO()
        with redirect_stdout(stream):
            result=main(['--config',str(ROOT/'projects/with_radar/config/board.json'),'--check'])
        self.assertEqual(result,0)
        state=json.loads(stream.getvalue())['radar_survey_readiness']
        self.assertTrue(state['ready'])
        self.assertEqual(state['missing'],[])
    # ***
    # 函数名字：fixture
    # 函数作用：创建人工地图，不把测试坐标写入实机配置，报文使用用户确认的二进制协议。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def fixture(self):
        directory=tempfile.TemporaryDirectory();self.addCleanup(directory.cleanup)
        config=load_config(ROOT/'projects/with_radar/config/board.json')
        config=Configuration(config.data,Path(directory.name))
        config.data['radar_survey']['field_file']='field.json'
        config.path('field.json').write_text(json.dumps(dict(confirmed=True,frame='test_field',
            start_poses={'4':[0,0,0],'24':[2,0,180]},cells=[{'id':7,'bounds_m':[.5,-.5,1.5,.5]}])))
        gyro=Mock();gyro.latest.return_value=(0,0);gyro.angle.return_value=(0,0)
        telemetry=Telemetry();survey=RadarSurvey(config,telemetry,gyro)
        survey.geometry=Mock();survey.geometry.circles.return_value=[dict(x_m=1,y_m=0,radius_m=.1)]
        survey.geometry.translation.return_value=dict(x_m=0,y_m=0)
        return config,survey,telemetry,gyro

    # ***
    # 函数名字：frame
    # 函数作用：创建时间戳与序号明确的人工雷达扫描。
    # 参数意义与范围：self：当前测试实例；sequence：正整数；timestamp：单调秒值。
    # ***
    def frame(self,sequence=1,timestamp=10.1):
        return RadarFrame(sequence,timestamp,tuple(ScanPoint(i*10,1,30) for i in range(30)),())

    # ***
    # 函数名字：test_start_only_then_immediate_report_without_shots_or_voting
    # 函数作用：确认起点后第一帧即发格号，下一有效扫描仍可发送，不等待shot或多帧投票。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_start_only_then_immediate_report_without_shots_or_voting(self):
        _,survey,telemetry,_=self.fixture()
        self.assertEqual(survey.tick(self.frame(),10.2,100),[])
        survey.confirm(4,10)
        self.assertEqual(survey.tick(self.frame(),10.2,100),[obstacle_ids_frame([7])])
        self.assertEqual(survey.tick(self.frame(2,10.2),10.3,100.1),[obstacle_ids_frame([7])])
        self.assertEqual(survey.tick(self.frame(2,10.2),10.31,100.11),[])
        self.assertEqual(telemetry.snapshot()['radar_survey']['ids'],[7])

    # ***
    # 函数名字：test_unconfirmed_field_does_not_emit_obstacles
    # 函数作用：地图确认被撤回时不发送无空间依据的格号。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_unconfirmed_field_does_not_emit_obstacles(self):
        _,survey,telemetry,_=self.fixture();survey.confirm(4,10)
        survey.field['confirmed']=False
        self.assertEqual(survey.tick(self.frame(2,10.2),10.3,100.1),[])
        self.assertIsNone(survey.pose)

    # ***
    # 函数名字：test_user_wire_example_count_and_qr_state_separation
    # 函数作用：逐字节核对[0x59,2,7,8]示例、去重计数及独立的二维码0x60状态码。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_user_wire_example_count_and_qr_state_separation(self):
        self.assertEqual(obstacle_ids_frame([7,8]),bytes.fromhex('5b592c022c072c085d'))
        self.assertEqual(obstacle_ids_frame([8,7,7]),obstacle_ids_frame([7,8]))
        self.assertEqual(len(state_frame(0x60,True)),5)
        self.assertEqual(state_frame(0x60,True),bytes.fromhex('5b602c015d'))
        self.assertEqual(len(obstacle_ids_frame([7])),7)
        for values in [[],[True],[-1],[256],list(range(256))]:
            with self.assertRaises(ValueError):obstacle_ids_frame(values)

    # ***
    # 函数名字：test_confirmed_map_numbering_centres_and_left_heading
    # 函数作用：验证用户确认的5×5区域编号、2.4米边界和两个朝左的近似起点。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_confirmed_map_numbering_centres_and_left_heading(self):
        field=json.loads((ROOT/'projects/with_radar/config/obstacles.json').read_text())
        self.assertEqual(len(field['cells']),25)
        self.assertEqual(field['start_poses']['4'],[2.16,2.16,180])
        self.assertEqual(field['start_poses']['24'],[2.16,.24,180])
        for start in [4,24]:
            x,y,_=field['start_poses'][str(start)]
            matches=[c['id'] for c in field['cells'] if c['bounds_m'][0]<=x<c['bounds_m'][2] and c['bounds_m'][1]<=y<c['bounds_m'][3]]
            self.assertEqual(matches,[start])

    # ***
    # 函数名字：test_stale_scan_gyro_dropout_and_map_gap_withdraw_pose
    # 函数作用：拒绝旧扫描、断流后不同陀螺仪连续区间及超期地图匹配。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_stale_scan_gyro_dropout_and_map_gap_withdraw_pose(self):
        _,survey,telemetry,gyro=self.fixture();survey.confirm(4,10)
        self.assertEqual(survey.tick(self.frame(),10.2,100),[obstacle_ids_frame([7])])
        gyro.angle.return_value=(1,1)
        self.assertEqual(survey.tick(self.frame(2,10.2),10.3,100.1),[])
        self.assertIsNone(survey.pose)
        self.assertEqual(telemetry.snapshot()['radar_survey']['state'],'reconfirmation_required')
        self.assertEqual(survey.tick(self.frame(3,10.3),20,110),[])
        self.assertIsNone(survey.pose)

    # ***
    # 函数名字：test_ambiguous_cells_and_no_circles_do_not_emit_ids
    # 函数作用：点簇非圆或映射落入两个重叠区域时不随意分配格号。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_ambiguous_cells_and_no_circles_do_not_emit_ids(self):
        _,survey,_,_=self.fixture();survey.confirm(4,10)
        survey.field['cells'].append({'id':9,'bounds_m':[.5,-.5,1.5,.5]})
        self.assertEqual(survey.tick(self.frame(),10.2,100),[])
        survey.geometry.circles.return_value=[]
        self.assertEqual(survey.tick(self.frame(2,10.2),10.3,100.1),[])

    # ***
    # 函数名字：test_gyro_yaw_controls_heading_and_mount_translation_is_ignored
    # 函数作用：验证航向来自陀螺仪，不被平移匹配结果覆盖，且显式忽略雷达安装平移。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_gyro_yaw_controls_heading_and_mount_translation_is_ignored(self):
        config,survey,_,gyro=self.fixture();config.data['radar']['extrinsic']=[10,20,0]
        survey.confirm(4,10);gyro.angle.return_value=(30,0)
        survey.tick(self.frame(),10.2,100)
        self.assertAlmostEqual(survey.pose['yaw_deg'],30)
        self.assertEqual(survey.pose['x_m'],0)
        self.assertEqual(survey.pose['y_m'],0)
        self.assertEqual(survey.pose['yaw_source'],'uart7_gyro')

    # ***
    # 函数名字：test_validation_rejects_invalid_parameters_and_fabricated_poses
    # 函数作用：检查拟圆参数、地图姿态和报文模板的输入边界。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_validation_rejects_invalid_parameters_and_fabricated_poses(self):
        config,_,_,_=self.fixture()
        self.assertEqual(validate_survey(config),[])
        config.data['radar_survey']['circle']['iterations']=float('nan')
        self.assertTrue(validate_survey(config))

    # ***
    # 函数名字：test_application_dispatches_only_start_confirmation_without_legacy_ack
    # 函数作用：以假设备执行应用主循环，确认起点到雷达调查且不产生旧shot/ack报文。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_application_dispatches_only_start_confirmation_without_legacy_ack(self):
        config=load_config(ROOT/'projects/with_radar/config/board.json')
        config.data['navigation']['enabled']=False
        app=Application(config)
        app.camera=Mock(role=None);app.camera.result.return_value=(None,())
        app.camera.drain_mode_events.return_value=()
        app.communication=Mock();app.communication.poll.return_value=['4','shot','24']
        app.radar=Mock();app.radar.result.return_value=self.frame()
        app.gyro=Mock();app.hmi=Mock();app.survey=Mock(pose=None)
        app.survey.tick.return_value=[obstacle_ids_frame([7])]

        # ***
        # 函数名字：finish
        # 函数作用：让假设备主循环执行一轮后正常退出。
        # 参数意义与范围：timeout：主循环请求的等待秒数，本测试不等待。
        # ***
        def finish(timeout):
            app.stop_event.set()

        with patch('car26.application.signal.signal'),patch('car26.application.time.monotonic',return_value=10),patch.object(app.stop_event,'wait',side_effect=finish):
            self.assertEqual(app.run(),0)
        self.assertEqual([c.args[0] for c in app.survey.confirm.call_args_list],[4,24])
        app.communication.send.assert_called_once_with(obstacle_ids_frame([7]))
        app.gyro.start.assert_called_once();app.gyro.close.assert_called_once()

    # ***
    # 函数名字：test_multiple_visible_ids_are_combined_in_one_packet
    # 函数作用：确认同圈看到7和8时num=2，合成一包而非两个旧单物块包。
    # 参数意义与范围：self：当前测试实例。
    # ***
    def test_multiple_visible_ids_are_combined_in_one_packet(self):
        _,survey,_,_=self.fixture();survey.confirm(4,10)
        survey.field['cells'].append({'id':8,'bounds_m':[1.5,-.5,2.5,.5]})
        survey.geometry.circles.return_value=[dict(x_m=1,y_m=0,radius_m=.1),dict(x_m=2,y_m=0,radius_m=.1)]
        self.assertEqual(survey.tick(self.frame(),10.2,100),[bytes.fromhex('5b592c022c072c085d')])

    # ***
    # 函数名字：test_native_circle_to_confirmed_map_and_wire_end_to_end
    # 函数作用：用人工极坐标圆弧经过真实原生拟圆、用户确认地图及二进制编码完整验证。
    # 参数意义与范围：self：当前测试实例；原生库来自本平台显式构建或项目Linux库。
    # ***
    def test_native_circle_to_confirmed_map_and_wire_end_to_end(self):
        library=Path(os.environ.get('CAR26_RADAR_GEOMETRY_LIBRARY',ROOT/'native/lib/libcar26_radar_geometry.so'))
        if not library.exists():self.skipTest('Build radar geometry for this platform first')
        config=load_config(ROOT/'projects/with_radar/config/board.json')
        gyro=Mock();gyro.latest.return_value=(0,0);gyro.angle.return_value=(0,0)
        survey=RadarSurvey(config,Telemetry(),gyro);survey.confirm(4,10)
        points=[]
        for i in range(40):
            angle=math.pi-1.2+i*2.4/39
            x,y=1+.1*math.cos(angle),.1*math.sin(angle)
            points.append(ScanPoint(math.degrees(math.atan2(-y,x))%360,math.hypot(x,y),30))
        points.sort(key=attrgetter('angle_deg'))
        for sequence,timestamp in [(1,10.1),(2,10.2)]:
            result=survey.tick(RadarFrame(sequence,timestamp,tuple(points),()),timestamp+.03,100+timestamp-10)
            self.assertEqual(result,[obstacle_ids_frame([2])])
            self.assertAlmostEqual(survey.pose['yaw_deg'],-180)
