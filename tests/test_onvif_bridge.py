import sys
import time
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import onvif_bridge


class OnvifBridgeTest(unittest.TestCase):
    def setUp(self):
        self.ptz = Mock()
        self.server = onvif_bridge.start(lambda: [{'deviceId': 'one', 'deviceName': 'Front & Side'}, {'deviceId': 'two'}], self.ptz, port=0)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, body, host=None):
        envelope = f'<s:Envelope xmlns:s="{onvif_bridge.SOAP}" xmlns:tds="{onvif_bridge.DEVICE}" xmlns:tptz="{onvif_bridge.PTZ}" xmlns:trt="{onvif_bridge.MEDIA}" xmlns:tt="{onvif_bridge.SCHEMA}"><s:Body>{body}</s:Body></s:Envelope>'
        headers = {'Content-Type': 'application/soap+xml'}
        if host:
            headers['Host'] = host
        req = Request(f'http://127.0.0.1:{self.server.server_port}/onvif/ptz_service', envelope.encode(), headers)
        return urlopen(req, timeout=3).read().decode()

    def test_profiles_include_camera_ids_and_escape_names(self):
        result = self.request('<trt:GetProfiles/>')
        self.assertIn('token="one"', result)
        self.assertIn('token="two"', result)
        self.assertIn('Front &amp; Side', result)

    def test_video_sources_include_camera_tokens(self):
        result = self.request('<trt:GetVideoSources/>')
        self.assertIn('<trt:VideoSources token="one">', result)
        self.assertIn('<trt:VideoSources token="two">', result)

    def test_listens_on_all_interfaces_and_advertises_requested_address(self):
        self.assertEqual(self.server.server_address[0], '0.0.0.0')
        result = self.request('<tds:GetCapabilities/>', '192.168.31.168:8899')
        self.assertIn('http://192.168.31.168:8899/onvif/media_service', result)
        self.assertIn('http://192.168.31.168:8899/onvif/ptz_service', result)

    def test_move_routes_to_profile_and_stops(self):
        self.request('<tptz:ContinuousMove><tptz:ProfileToken>two</tptz:ProfileToken><tptz:Velocity><tt:PanTilt x="1" y="0"/></tptz:Velocity></tptz:ContinuousMove>')
        self.ptz.move.assert_called_once_with('two', 'right')
        self.request('<tptz:Stop><tptz:ProfileToken>two</tptz:ProfileToken></tptz:Stop>')
        self.ptz.stop.assert_called_once_with('two')

    def test_move_times_out(self):
        self.request('<tptz:ContinuousMove><tptz:ProfileToken>one</tptz:ProfileToken><tptz:Velocity><tt:PanTilt x="0" y="1"/></tptz:Velocity></tptz:ContinuousMove>')
        time.sleep(2.2)
        self.ptz.stop.assert_called_once_with('one')
