"""Native graph contract tests; run after installing pyproject dependencies."""
import importlib.util
import unittest
from homefix.main import HomeFixAssistant

@unittest.skipUnless(importlib.util.find_spec('langgraph'), 'LangGraph not installed')
class NativeGraphTests(unittest.TestCase):
    def test_parallel_and_reset(self):
        a=HomeFixAssistant(native_offline=True)
        response=a.ask('find plumber and check BKG-203')
        self.assertIn('SVC002',response);self.assertIn('BKG-203',response)
        self.assertNotIn('BKG-203',a.ask('hi'))
    def test_interrupt_resume(self):
        a=HomeFixAssistant(native_offline=True)
        self.assertIn('BKG-201',a.ask('track booking',clarify=lambda _: 'BKG-201'))
    def test_parallel_interrupt(self):
        a=HomeFixAssistant(native_offline=True)
        text=a.ask('recommend AC service and check my booking',clarify=lambda _: 'BKG-203')
        self.assertIn('SVC001',text);self.assertIn('BKG-203',text)
    def test_memory(self):
        a=HomeFixAssistant(native_offline=True);a.ask('find AC service');self.assertIn('SVC001',a.ask('what is the price?'))
