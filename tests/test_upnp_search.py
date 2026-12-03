"""The UPnP search has to reach the router on a machine with several network adapters."""
import socket
import unittest
from unittest import mock

from core import portforward as P


class FakeSocket:
    def __init__(self, refuse=()):
        self.options, self.sent, self.refuse = [], [], refuse

    def setsockopt(self, *args):
        self.options.append(args)

    def sendto(self, data, address):
        if address[0] in self.refuse:
            raise OSError("unreachable")
        self.sent.append(address)


class SearchTest(unittest.TestCase):
    def send(self, s):
        with mock.patch.object(P, "primary_ip", return_value="10.0.0.39"):
            P._send_search(s, b"M-SEARCH", "10.0.0.1")

    def test_leaves_by_the_adapter_facing_the_router_and_asks_it_directly(self):
        s = FakeSocket()
        self.send(s)
        self.assertEqual(s.options, [(socket.IPPROTO_IP, socket.IP_MULTICAST_IF,
                                      socket.inet_aton("10.0.0.39"))])
        self.assertEqual(s.sent, [("239.255.255.250", 1900), ("10.0.0.1", 1900)])

    def test_one_way_failing_is_enough(self):
        s = FakeSocket(refuse=("239.255.255.250",))
        self.send(s)
        self.assertEqual(s.sent, [("10.0.0.1", 1900)])

    def test_both_failing_is_an_error(self):
        with self.assertRaises(OSError):
            self.send(FakeSocket(refuse=("239.255.255.250", "10.0.0.1")))


if __name__ == "__main__":
    unittest.main()
