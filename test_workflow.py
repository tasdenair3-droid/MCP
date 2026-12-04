"""Business logic tests; uses real SDK if installed, otherwise registration stub."""
import sys, types, inspect, asyncio, unittest, time
try:
    from mcp.server.fastmcp import FastMCP
    MODE='real SDK registration'
except ImportError:
    MODE='stub SDK registration'
    class FastMCP:
        def __init__(self,*a,**kw): pass
        def tool(self): return lambda f:f
        def custom_route(self,*a,**kw): return lambda f:f
    for name in ('mcp','mcp.server','mcp.server.fastmcp'):
        sys.modules[name]=types.ModuleType(name)
    sys.modules['mcp.server.fastmcp'].FastMCP=FastMCP
import server as s
class Workflow(unittest.TestCase):
    def test_full_workflow(self):
        self.assertEqual(len(s.TRACKING_DATA),20)
        self.assertFalse(s.verify_customer('1006','000000')['ok'])
        v=s.verify_customer('t r k-1006','123 461'); self.assertTrue(v['ok']); t=v['session_token']; n=v['tracking_number']
        self.assertEqual(s.track_package(n,t)['eta'],'Friday')
        self.assertEqual(s.check_expedited_delivery(n,t)['price_cents'],999)
        self.assertEqual(s.generate_payment_link(n,t,True)['error_code'],'EMAIL_NOT_SAVED')
        for email,confirmed,code in [('',True,'EMAIL_MISSING'),('bad',True,'EMAIL_INVALID'),('a@example.com',False,'EMAIL_CONFIRMATION_REQUIRED')]:
            self.assertEqual(s.capture_customer_email(n,t,email,confirmed)['error_code'],code)
        self.assertFalse(s.capture_customer_email('TRK1007',t,'a@example.com',True)['ok'])
        self.assertTrue(s.capture_customer_email(n,t,'Demo at EXAMPLE dot com',True)['email_saved'])
        self.assertEqual(s.generate_payment_link(n,t,False)['error_code'],'CONSENT_REQUIRED')
        other=s.verify_customer(n,'123461')['session_token']; self.assertEqual(s.generate_payment_link(n,other,True)['error_code'],'EMAIL_NOT_SAVED')
        p=s.generate_payment_link(n,t,True); self.assertTrue(p['ok']); oid=p['payment_id']; self.assertEqual(p['email']['recipient'],'Demo@example.com'); self.assertIn(p['payment_url'],p['email']['body'])
        self.assertEqual(s.generate_payment_link(n,t,True)['payment_id'],oid)
        self.assertFalse(s.capture_customer_email(n,t,'other@example.com',True)['ok'])
        self.assertTrue(s.capture_customer_email(n,t,'Demo@example.com',True)['ok'])
        self.assertFalse(s.verify_payment(n,t,oid)['paid']); self.assertFalse(s.confirm_delivery_upgrade(n,t,oid)['ok']); self.assertFalse(s.send_confirmation(n,t,oid)['ok'])
        req=types.SimpleNamespace(path_params={'payment_id':oid},method='GET'); self.assertEqual(asyncio.run(s.demo_pay(req)).status_code,200)
        req.method='POST'; self.assertEqual(asyncio.run(s.demo_pay(req)).status_code,200)
        self.assertTrue(s.verify_payment(n,t,oid)['paid']); f=s.confirm_delivery_upgrade(n,t,oid); self.assertEqual(f['delivery_eta'],'Thursday'); self.assertEqual(f['revenue_cents'],999); self.assertEqual(s.confirm_delivery_upgrade(n,t,oid),f)
        e=s.send_confirmation(n,t,oid); self.assertEqual(e['email']['recipient'],p['email']['recipient']); self.assertEqual(e,s.send_confirmation(n,t,oid)); self.assertEqual(s.track_package(n,t)['eta'],'Thursday')
        s.sessions[t]['expires_at']=time.time()-1; self.assertFalse(s.track_package(n,t)['ok'])
        self.assertEqual(len(s.orders),1)
    def test_schema_signatures(self):
        for fn,count in [(s.capture_customer_email,4),(s.generate_payment_link,3)]:
            params=inspect.signature(fn).parameters; self.assertEqual(len(params),count); self.assertTrue(all(p.default is inspect.Parameter.empty for p in params.values()))
if __name__=='__main__':
    print(MODE,flush=True); unittest.main(verbosity=2)
