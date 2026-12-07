# -*- coding: utf-8 -*-
"""
Offline unit tests for tests.utils.dns_lookup.

A domain with many TXT records (SPF split over several strings, verification
records and so on) does not fit in a plain UDP answer. Without EDNS and a TCP
retry the answer came back empty, and test 24 reported a missing SPF record
for domains that have one. These tests fake the DNS server, so no network
access is needed. Run from the repository root:

    python -m unittest unittests.test_dns_lookup
"""
import os
import sys
import unittest
from unittest import mock

# Make the repository root importable when run as `python -m unittest ...`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import dns.flags  # noqa: E402  pylint: disable=wrong-import-position
import dns.message  # noqa: E402  pylint: disable=wrong-import-position
import dns.query  # noqa: E402  pylint: disable=wrong-import-position
import dns.rdatatype  # noqa: E402  pylint: disable=wrong-import-position
import dns.rrset  # noqa: E402  pylint: disable=wrong-import-position
from tests import utils  # noqa: E402  pylint: disable=wrong-import-position

SPF_STRINGS = (
    '"v=spf1 ip4:192.0.2.0/24 include:spf.protection.outlook.com " '
    '"include:_spf.example.net ~all"'
)


def _full_answer(query):
    """A large TXT answer: an SPF record split in two strings plus padding."""
    response = dns.message.make_response(query)
    rrset = dns.rrset.from_text(
        query.question[0].name, 300, "IN", "TXT",
        SPF_STRINGS,
        *[f'"site-verification={"x" * 60}{i}"' for i in range(25)],
    )
    response.answer.append(rrset)
    return response


def _truncated_answer(query):
    """What a server sends over UDP when the answer does not fit."""
    response = dns.message.make_response(query)
    response.flags |= dns.flags.TC
    return response


class DnsLookupTests(unittest.TestCase):
    """dns_lookup() must survive answers that do not fit in UDP."""

    def setUp(self):
        patches = [
            mock.patch.object(utils, "has_cache_file", return_value=False),
            mock.patch.object(utils, "set_cache_file"),
            mock.patch.object(
                utils, "get_config",
                side_effect=lambda name: 60 if name == "general.cache.max-age" else "192.0.2.53"),
            mock.patch.object(utils.time, "sleep"),
        ]
        for patcher in patches:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.sent = []

    def _udp(self, query, *_args, **kwargs):
        self.sent.append(query)
        response = _truncated_answer(query)
        if kwargs.get("raise_on_truncation", False) or (len(_args) > 8 and _args[8]):
            raise dns.message.Truncated(message=response)
        return response

    @staticmethod
    def _tcp(query, *_args, **_kwargs):
        return _full_answer(query)

    def test_truncated_udp_answer_is_retried_over_tcp(self):
        with mock.patch.object(dns.query, "udp", side_effect=self._udp), \
                mock.patch.object(dns.query, "tcp", side_effect=self._tcp) as tcp:
            records = utils.dns_lookup("example.se", dns.rdatatype.TXT)

        tcp.assert_called_once()
        spf = [r for r in records if r.startswith("v=spf1 ")]
        self.assertEqual(
            spf,
            ["v=spf1 ip4:192.0.2.0/24 include:spf.protection.outlook.com "
             "include:_spf.example.net ~all"],
        )
        self.assertEqual(len(records), 26)

    def test_query_uses_edns(self):
        with mock.patch.object(dns.query, "udp", side_effect=self._udp), \
                mock.patch.object(dns.query, "tcp", side_effect=self._tcp):
            utils.dns_lookup("example.se", dns.rdatatype.TXT)

        self.assertEqual(self.sent[0].edns, 0)
        self.assertEqual(self.sent[0].payload, 1232)

    def test_small_answer_stays_on_udp(self):
        def udp(query, *_args, **_kwargs):
            response = dns.message.make_response(query)
            response.answer.append(dns.rrset.from_text(
                query.question[0].name, 300, "IN", "TXT", '"v=spf1 -all"'))
            return response

        with mock.patch.object(dns.query, "udp", side_effect=udp), \
                mock.patch.object(dns.query, "tcp") as tcp:
            records = utils.dns_lookup("example.se", dns.rdatatype.TXT)

        tcp.assert_not_called()
        self.assertEqual(records, ["v=spf1 -all"])


if __name__ == "__main__":
    unittest.main()
