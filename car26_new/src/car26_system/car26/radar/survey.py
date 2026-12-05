# Purpose: run start-confirmed lidar circle classification with gyro-authoritative heading.
import json
import math
from pathlib import Path
from .geometry import RadarGeometry
from .processing import point_xy, transform_xy
from ..communication.protocol import obstacle_ids_frame


# ***
# 函数名字：validate_survey
# 函数作用：验证雷达调查参数与显式地图，不以旧摄像头格号或仿真出生点填补实机数据。
# 参数意义与范围：configuration：项目Configuration实例；check_files：是否核对设备及原生库文件存在。
# ***
def validate_survey(configuration, check_files=False):
    survey = configuration.data.get('radar_survey', {'enabled': False})
    if survey.get('enabled') is False:
        return []
    errors = []
    try:
        if survey['enabled'] is not True or not configuration.data['radar']['enabled']:
            errors.append('SURVEY_REQUIRES_RADAR')
        if configuration.data['mission']['entry'] == 'full':
            errors.append('SURVEY_REJECTS_LEGACY_SHOT_FLOW')
        limits = {'minimum_points': (5, 8192), 'iterations': (1, 256), 'tolerance_m': (.0001, .1),
                  'minimum_inlier_ratio': (.5, 1), 'minimum_arc_deg': (10, 360),
                  'minimum_radius_m': (.001, 2), 'maximum_radius_m': (.01, 5), 'cluster_gap_m': (.001, 1)}
        for key, bounds in limits.items():
            value = survey['circle'][key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not bounds[0] <= value <= bounds[1]:
                errors.append('INVALID_SURVEY_CIRCLE:' + key)
        if any(type(survey['circle'][k]) is not int for k in ['minimum_points', 'iterations']):
            errors.append('INVALID_SURVEY_INTEGER')
        if survey['circle']['minimum_radius_m'] >= survey['circle']['maximum_radius_m']:
            errors.append('INVALID_SURVEY_RADIUS_RANGE')
        for key, bounds in {'association_m': (.001, 1), 'maximum_step_m': (.001, 2),
                            'map_cell_m': (.005, .5), 'maximum_gap_s': (.1, 2)}.items():
            value = survey['localization'][key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not bounds[0] <= value <= bounds[1]:
                errors.append('INVALID_SURVEY_LOCALIZATION:' + key)
        for key, low, high in [('minimum_pairs', 5, 8192), ('maximum_cells', 20, 32768)]:
            value = survey['localization'][key]
            if type(value) is not int or not low <= value <= high:
                errors.append('INVALID_SURVEY_LOCALIZATION:' + key)
        gyro = survey['gyro']
        if gyro['yaw_sign'] not in (-1, 1) or type(gyro['yaw_sign']) is not int:
            errors.append('INVALID_GYRO_YAW_SIGN')
        if not isinstance(gyro['device'], str) or not gyro['device'] or gyro['baudrate'] != 115200:
            errors.append('INVALID_GYRO_UART7')
        if gyro['device'] in (configuration.data['radar']['device'], configuration.data['communication']['device']):
            errors.append('GYRO_DEVICE_CONFLICT')
        if not isinstance(gyro['gap_s'], (int, float)) or isinstance(gyro['gap_s'], bool) or not .02 <= gyro['gap_s'] <= .5:
            errors.append('INVALID_GYRO_GAP')
        if survey['ignore_sensor_translation'] is not True:
            errors.append('SURVEY_TRANSLATION_POLICY_REQUIRED')
        data = json.loads(configuration.path(survey['field_file']).read_text(encoding='utf-8'))
        if type(data['confirmed']) is not bool or not isinstance(data['frame'], str) or not data['frame']:
            errors.append('INVALID_SURVEY_FIELD')
        if data['confirmed']:
            for start in ['4', '24']:
                pose = data['start_poses'][start]
                if (not isinstance(pose, list) or len(pose) != 3 or not all(type(v) in (int, float) and math.isfinite(v) for v in pose)
                        or abs(pose[0]) > 10000 or abs(pose[1]) > 10000 or abs(pose[2]) > 3600):
                    errors.append('SURVEY_START_POSE_REQUIRED:' + start)
            cells = data['cells']
            if not cells or len(cells) > 255 or len({c['id'] for c in cells}) != len(cells):
                errors.append('INVALID_SURVEY_CELLS')
            for cell in cells:
                bounds = cell['bounds_m']
                if (type(cell['id']) is not int or not 0 <= cell['id'] <= 255 or len(bounds) != 4
                        or not all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 10000 for v in bounds)
                        or bounds[0] >= bounds[2] or bounds[1] >= bounds[3]):
                    errors.append('INVALID_SURVEY_CELL')
        if check_files:
            if not configuration.path(survey['native_library']).is_file():
                errors.append('RADAR_GEOMETRY_LIBRARY_MISSING')
            if not Path(gyro['device']).exists():
                errors.append('GYRO_DEVICE_MISSING')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        errors.append('INVALID_RADAR_SURVEY_CONFIG:' + str(error))
    return errors


class RadarSurvey:
    # ***
    # 函数名字：__init__
    # 函数作用：创建调查和局部地图状态，不打开设备或读取仿真真值。
    # 参数意义与范围：self：当前实例；configuration：已验证配置；telemetry：共享状态容器；gyro：唯一陀螺仪接收模块。
    # ***
    def __init__(self, configuration, telemetry, gyro):
        self.configuration, self.telemetry, self.gyro = configuration, telemetry, gyro
        self.settings = configuration.data['radar_survey']
        self.field = json.loads(configuration.path(self.settings['field_file']).read_text(encoding='utf-8'))
        self.geometry = None
        self.start_id = None
        self.confirmed_at = None
        self.anchor = None
        self.position = None
        self.map = {}
        self.last_sequence = None
        self.last_timestamp = None
        self.pose = None
        self.telemetry.update('radar_survey', state='waiting_start', start=None, ids=[], pose=None)

    # ***
    # 函数名字：confirm
    # 函数作用：只接受4或24起点确认；无需shot、ack或三轮摄像头投票。
    # 参数意义与范围：self：当前实例；start：整数4或24；now：主机单调确认时间秒值。
    # ***
    def confirm(self, start, now):
        if type(start) is not int or start not in (4, 24):
            raise ValueError('INVALID_SURVEY_START')
        if self.start_id == start and self.pose is not None:
            return
        self.start_id, self.confirmed_at = start, now
        self.anchor = self.gyro.latest(now)
        self.position = None
        self.map.clear()
        self.pose = None
        self.last_timestamp = self.last_sequence = None
        self.telemetry.update('radar_survey', state='start_confirmed', start=start, ids=[], pose=None)

    # ***
    # 函数名字：invalidate
    # 函数作用：立即撤销过期定位及格号结果，不复用旧结果冒充当前观测。
    # 参数意义与范围：self：当前实例；reason：非空诊断状态字符串。
    # ***
    def invalidate(self, reason):
        self.pose = None
        self.telemetry.update('radar_survey', state=reason, ids=[], pose=None)

    # ***
    # 函数名字：tick
    # 函数作用：每个新鲜扫描立即拟圆、按陀螺仪航向定位并归类，只发送本帧实际可见格号。
    # 参数意义与范围：self：当前实例；frame：RadarFrame或None；now：当前单调秒；now_unix：同次采样Unix秒。
    # ***
    def tick(self, frame, now, now_unix):
        if frame is None or not 0 <= now-frame.timestamp <= self.configuration.data['radar']['stream_timeout_s']:
            self.invalidate('waiting_fresh_radar')
            return []
        if self.last_timestamp is not None and now-self.last_timestamp > self.settings['localization']['maximum_gap_s']:
            self.invalidate('reconfirmation_required')
            return []
        if frame.sequence == self.last_sequence:
            return []
        self.last_sequence = frame.sequence
        if self.start_id is None:
            self.invalidate('waiting_start')
            return []
        if not self.field['confirmed']:
            self.invalidate('waiting_field_configuration')
            return []
        if frame.timestamp <= self.confirmed_at:
            return []
        sample = self.gyro.angle(frame.timestamp)
        latest = self.gyro.latest(now)
        if self.anchor is None or sample is None or latest is None:
            self.invalidate('waiting_synchronized_gyro_or_start_reconfirmation')
            return []
        if sample[1] != self.anchor[1] or latest[1] != self.anchor[1]:
            self.invalidate('reconfirmation_required')
            return []
        if self.geometry is None:
            self.geometry = RadarGeometry(self.configuration.path(self.settings['native_library']))
        initial = self.field['start_poses'][str(self.start_id)]
        yaw = (initial[2]+self.settings['gyro']['yaw_sign']*(sample[0]-self.anchor[0])+180)%360-180
        extrinsic = (0, 0, self.configuration.data['radar']['extrinsic'][2])
        rotated = [transform_xy(*point_xy(p), extrinsic, yaw) for p in frame.points]
        rotated = [p for p in rotated if all(math.isfinite(v) for v in p)]
        if len(rotated) < self.settings['localization']['minimum_pairs']:
            self.invalidate('insufficient_scan_geometry')
            return []
        if self.position is None:
            position = initial[:2]
        else:
            result = self.geometry.translation(rotated, list(self.map.values()), self.position, self.settings['localization'])
            if result is None:
                self.invalidate('translation_unobservable')
                return []
            position = (result['x_m'], result['y_m'])
        cell_size = self.settings['localization']['map_cell_m']
        additions = {}
        for x, y in rotated:
            x, y = x+position[0], y+position[1]
            additions[(math.floor(x/cell_size), math.floor(y/cell_size))] = (x, y)
        if len(self.map.keys() | additions.keys()) > self.settings['localization']['maximum_cells']:
            self.invalidate('map_capacity_requires_reset')
            return []
        self.map.update(additions)
        self.position = position
        self.last_timestamp = frame.timestamp
        self.pose = dict(valid=True, frame=self.field['frame'], x_m=position[0], y_m=position[1],
                         yaw_deg=yaw, timestamp_unix=now_unix-(now-frame.timestamp), yaw_source='uart7_gyro',
                         initialization=self.field.get('initialization', 'explicit_start_pose'))
        circles = self.geometry.circles(frame.points, self.settings['circle'])
        ids = set()
        for circle in circles:
            x, y = transform_xy(circle['x_m'], circle['y_m'], extrinsic, yaw)
            x, y = x+position[0], y+position[1]
            matches = [cell['id'] for cell in self.field['cells'] if cell['bounds_m'][0] <= x < cell['bounds_m'][2]
                       and cell['bounds_m'][1] <= y < cell['bounds_m'][3]]
            circle.update(map_x_m=x, map_y_m=y, map_id=matches[0] if len(matches) == 1 else None)
            if len(matches) == 1:
                ids.add(matches[0])
        ids = sorted(ids)
        self.telemetry.update('radar_survey', state='tracking',
                              start=self.start_id, ids=ids, circles=circles, pose=self.pose,
                              scan_sequence=frame.sequence, map_cells=len(self.map), translation_ignored=True)
        return [obstacle_ids_frame(ids)] if ids else []
