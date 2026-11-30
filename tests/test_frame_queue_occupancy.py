import unittest
from types import SimpleNamespace
from unittest.mock import patch

from acquisition_sdk import AxisFrameData, FrameAxisData as CloudRow, FrameQueueManager
from model.MovingFrameData import SendMovingFrameData


class FrameQueueOccupancyTests(unittest.TestCase):
    def test_frame_occupancy_tracks_insertion_eviction_overwrite_and_clear(self):
        manager = FrameQueueManager("model/tomls/SystemConfig.toml", stack_size=3, y_min=0, y_max=20, x_min=0, x_max=20)
        empty = AxisFrameData([CloudRow(0, 0, 0)])
        occupied = AxisFrameData([CloudRow(0, 0, -1)])
        self.assertFalse(manager.has_any_frame_data())
        manager.push_frame("left", occupied, repeat_count=2)
        manager.push_frame("left", empty, repeat_count=2)
        self.assertTrue(manager.has_any_frame_data())
        manager.push_frame("left", empty)
        self.assertFalse(manager.has_any_frame_data())
        self.assertTrue(manager.replace_frame_range("right", 1, occupied, repeat_count=8))
        manager.clear("left")
        self.assertTrue(manager.has_any_frame_data())
        self.assertFalse(manager.replace_frame_range("right", 3, empty))
        self.assertTrue(manager.replace_frame_range("right", 1, empty, repeat_count=2))
        self.assertFalse(manager.has_any_frame_data())
        manager.push_frame("right", occupied, repeat_count=8)
        manager.clear("right")
        self.assertFalse(manager.has_any_frame_data())

    def test_plc_cycle_sends_one_planned_motion_frame(self):
        from queue import Queue
        from control.PlcCommunicationProcess import PlcCommunicationProcess

        proc = PlcCommunicationProcess(Queue(), Queue(), Queue())
        proc.simulation_mode = False
        proc.plc = SimpleNamespace(send_frame=None)
        frame = SendMovingFrameData(HeartBeat=1)
        with patch("control.PlcCommunicationProcess.time.sleep", side_effect=[None, SystemExit]), \
                patch("control.PlcCommunicationProcess.check_and_rotate_log"), patch.object(proc, "_update_plc_data", return_value=True), \
                patch.object(proc, "_process_pending_scan_data"), patch.object(proc, "_update_enable_value"), \
                patch.object(proc, "_axis_to_moving_frame", return_value=frame), patch.object(proc.plc, "send_frame") as send:
            with self.assertRaises(SystemExit):
                proc._run_main_loop()
        send.assert_called_once_with(frame)
