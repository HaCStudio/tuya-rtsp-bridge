"""Exercise the bridge with the ONVIF client used by Frigate."""
import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import onvif_bridge
from onvif import ONVIFCamera


class OnvifClientTest(unittest.TestCase):
    def test_client_discovers_camera_with_documented_credentials(self):
        server = onvif_bridge.start(lambda: [{'deviceId': 'garden'}], Mock(), port=0)

        async def check():
            camera = ONVIFCamera('127.0.0.1', server.server_port, 'frigate', 'frigate')
            try:
                await camera.update_xaddrs()
                media = await camera.create_media_service()
                profiles = await media.GetProfiles()
                self.assertEqual(profiles[0].token, 'garden')
                sources = await media.GetVideoSources()
                self.assertEqual(sources[0].token, 'garden')
            finally:
                await camera.close()

        try:
            asyncio.run(check())
        finally:
            server.shutdown()
            server.server_close()
