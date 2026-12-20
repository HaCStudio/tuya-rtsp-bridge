package rtsp

import (
	"net"
	"testing"
	"time"

	"github.com/pion/rtp"
	"tuya-ipc-terminal/pkg/storage"
)

func TestStalledVideoRetiresOnlyAffectedStream(t *testing.T) {
	server := NewRTSPServer(8554, nil)
	camera := &storage.CameraInfo{DeviceName: "garden", DeviceID: "garden"}
	stream := NewCameraStream(camera, "hd", nil, nil, server)
	stream.active = true
	server.streams[stream.streamId] = stream
	other := NewCameraStream(&storage.CameraInfo{DeviceID: "other"}, "hd", nil, nil, server)
	server.streams[other.streamId] = other
	client, peer := net.Pipe()
	defer peer.Close()
	stream.clients["one"] = &RTSPClient{conn: client, session: "one"}
	now := time.Now()
	stream.webrtcBridge.rtpForwarder.lastVideoPacket.Store(now.Add(-videoStallTimeout).UnixNano())
	if !stream.recoverStalledVideo(now) || !stream.retired {
		t.Fatal("stalled stream was not retired")
	}
	if server.streams[stream.streamId] != nil || server.streams[other.streamId] != other {
		t.Fatal("recovery removed the wrong stream")
	}
	if _, err := peer.Write([]byte{1}); err == nil {
		t.Fatal("stalled client connection remained open")
	}
	if stream.AddClient(&RTSPClient{session: "late"}) {
		t.Fatal("retired stream accepted a new client")
	}
}

func TestVideoMonitorIgnoresHealthyAndIdleStreams(t *testing.T) {
	camera := &storage.CameraInfo{DeviceName: "garden", DeviceID: "garden"}
	stream := NewCameraStream(camera, "hd", nil, nil, nil)
	stream.active = true
	now := time.Now()
	if stream.recoverStalledVideo(now) {
		t.Fatal("idle stream should not be retired")
	}
	stream.clients["one"] = &RTSPClient{session: "one"}
	stream.webrtcBridge.rtpForwarder.ForwardVideoPacket(&rtp.Packet{Payload: []byte{1}}, false)
	if stream.recoverStalledVideo(time.Now()) {
		t.Fatal("stream receiving video should not be retired")
	}
}

func TestOldStreamCannotRemoveReplacement(t *testing.T) {
	server := NewRTSPServer(8554, nil)
	old := &CameraStream{}
	replacement := &CameraStream{}
	server.streams["camera-hd"] = replacement
	server.removeStream("camera-hd", old)
	if server.streams["camera-hd"] != replacement {
		t.Fatal("old stream removed replacement")
	}
}

func TestFailedConnectionRetiresStreamAndAllowsRetry(t *testing.T) {
	server := NewRTSPServer(8554, nil)
	camera := &storage.CameraInfo{DeviceName: "garden", DeviceID: "garden"}
	stream, err := server.getOrCreateStream(camera, "hd", nil)
	if err != nil {
		t.Fatal(err)
	}
	client, peer := net.Pipe()
	defer peer.Close()
	stream.clients["one"] = &RTSPClient{conn: client, session: "one"}
	stream.retireStream()
	if _, err := peer.Write([]byte{1}); err == nil {
		t.Fatal("failed stream kept client connected")
	}
	replacement, err := server.getOrCreateStream(camera, "hd", nil)
	if err != nil || replacement == stream {
		t.Fatal("failed stream was reused", err)
	}
}

func TestConnectionAttemptTimesOut(t *testing.T) {
	bridge := NewWebRTCBridge(&storage.CameraInfo{}, "hd", nil, nil)
	if err := bridge.waitForConnection(10 * time.Millisecond); err == nil {
		t.Fatal("connection attempt did not time out")
	}
	bridge.Stop()
	bridge.Stop()
}
