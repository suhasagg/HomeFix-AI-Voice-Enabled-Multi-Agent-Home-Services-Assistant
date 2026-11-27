import unittest
from homefix.graph import OfflineGraph
from homefix.main import HomeFixAssistant
from homefix.tools.rag import lexical_rank, budget
from homefix.tools.booking_tools import find_booking, get_booking_status, extract_identifier
from homefix.data.services import SERVICE_CATALOG
from homefix.data.bookings import BOOKING_DATABASE

class HomeFixTests(unittest.TestCase):
    def test_catalog_size(self): self.assertEqual(len(SERVICE_CATALOG),8)
    def test_bookings_size(self): self.assertEqual(len(BOOKING_DATABASE),5)
    def test_referential_integrity(self): self.assertTrue(all(b['service_id'] in {i['id'] for i in SERVICE_CATALOG} for b in BOOKING_DATABASE.values()))
    def test_greeting(self): self.assertIn('Hello',OfflineGraph().invoke('hi')['final_answer'])
    def test_budget(self): self.assertEqual(budget('plumber under ₹1,000'),999)
    def test_budget_override(self): self.assertEqual(budget('under 500 follow-up under 800'),799)
    def test_strict_budget(self): self.assertFalse(lexical_rank('AC under 499'))
    def test_inclusive_budget(self): self.assertEqual(lexical_rank('AC up to 499')[0][0]['id'],'SVC001')
    def test_same_day(self): self.assertFalse(lexical_rank('same-day cleaning'))
    def test_plumbing(self): self.assertEqual(lexical_rank('leaking pipe')[0][0]['id'],'SVC002')
    def test_fridge(self): self.assertEqual([i['id'] for i,s in lexical_rank('fridge repair')],['SVC005'])
    def test_unknown_service(self): self.assertFalse(lexical_rank('quantum teleportation'))
    def test_booking_case(self): self.assertEqual(find_booking(' bkg-201 ')[0],'BKG-201')
    def test_tracking(self): self.assertEqual(find_booking('hf203trk')[0],'BKG-203')
    def test_email(self): self.assertEqual(find_booking('MAYA@example.com')[0],'BKG-201')
    def test_booking_missing(self): self.assertIn('No booking found',get_booking_status('BKG-999'))
    def test_booking_privacy(self): self.assertNotIn('example.com',get_booking_status('BKG-201'))
    def test_identifier(self): self.assertEqual(extract_identifier('track HF201TRK please'),'HF201TRK')
    def test_direct(self): self.assertIn('Technician En Route',OfflineGraph().invoke('track BKG-201')['final_answer'])
    def test_interrupt(self):
        g=OfflineGraph();self.assertIn('interrupt',g.invoke('where is my booking?'));self.assertIn('Technician Assigned',g.resume('BKG-203')['final_answer'])
    def test_interrupt_bad(self):
        g=OfflineGraph();g.invoke('track booking');self.assertIn('Invalid identifier',g.resume('none')['final_answer'])
    def test_parallel_intent(self):
        r=OfflineGraph().invoke('find a plumber and check BKG-203');self.assertEqual(len(r['route']),2);self.assertIn('SVC002',r['final_answer']);self.assertIn('BKG-203',r['final_answer'])
    def test_mixed_interrupt(self):
        g=OfflineGraph();self.assertIn('interrupt',g.invoke('recommend AC service and check my booking'));a=g.resume('BKG-203')['final_answer'];self.assertIn('SVC001',a);self.assertIn('BKG-203',a)
    def test_policy_no_interrupt(self): self.assertIn('80%',OfflineGraph().invoke('refund policy')['final_answer'])
    def test_memory(self):
        g=OfflineGraph();g.invoke('find AC service');self.assertIn('SVC001',g.invoke('what is the price?')['final_answer'])
    def test_reset(self):
        g=OfflineGraph();g.invoke('find AC service');g.reset();self.assertNotIn('SVC001',g.invoke('what is the price?')['final_answer'])
    def test_stale_branch(self):
        g=OfflineGraph();g.invoke('find plumber and check BKG-203');self.assertNotIn('BKG-203',g.invoke('hi')['final_answer'])
    def test_no_silent_identity_reuse(self):
        g=OfflineGraph();g.invoke('track BKG-201');self.assertIn('interrupt',g.invoke('track my booking'))
    def test_pending_guard(self):
        g=OfflineGraph();g.invoke('track booking');self.assertRaises(RuntimeError,g.invoke,'hi')
    def test_safety(self): self.assertIn('immediate danger',OfflineGraph().invoke('gas leak repair')['final_answer'])
    def test_cli_callback(self): self.assertIn('Completed',HomeFixAssistant(offline=True).ask('track booking',clarify=lambda _: 'BKG-204'))
    def test_history_bound(self):
        g=OfflineGraph();[g.invoke('hi') for _ in range(9)];self.assertEqual(len(g.history),6)
    def test_email_history(self):
        g=OfflineGraph();g.invoke('track maya@example.com');self.assertNotIn('maya@example.com',str(g.history))

if __name__=='__main__': unittest.main()
