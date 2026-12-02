import os, secrets, time, hmac
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

mcp = FastMCP('logistics_revenue_mcp', host='0.0.0.0', port=int(os.getenv('PORT','8000')), stateless_http=True, json_response=True)
# Sample tracking records transcribed from the supplied table.
# 2002001 has no ETA in the source; do not invent one.
TRACKING_DATA = [
    ('2002001', '123456', None),
    ('2002002', '123457', 'Monday'),
    ('2002003', '123458', 'Tuesday'),
    ('2002004', '123459', 'Wednesday'),
    ('2002005', '123460', 'Thursday'),
    ('2002006', '123461', 'Friday'),
    ('2002007', '123462', 'Saturday'),
    ('2002008', '123463', 'Sunday'),
    ('2002009', '123464', 'Monday'),
    ('2002010', '123465', 'Tuesday'),
    ('2002011', '123466', 'Wednesday'),
    ('2002012', '123467', 'Thursday'),
    ('2002013', '123468', 'Friday'),
    ('2002014', '123469', 'Saturday'),
    ('2002015', '123470', 'Sunday'),
    ('2002016', '123471', 'Monday'),
    ('2002017', '123472', 'Tuesday'),
    ('2002018', '123473', 'Wednesday'),
    ('2002019', '123474', 'Thursday'),
    ('2002020', '123475', 'Friday'),
]
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
# Status, location and price are illustrative demo defaults, not source data.
# For known ETAs, assume a one-day-earlier upgrade is available in this demo.
shipments = {
    tracking: {
        'pin': pin, 'eta': eta, 'status': 'In transit',
        'location': 'Regional distribution hub',
        'expedited_eta': WEEKDAYS[(WEEKDAYS.index(eta)-1) % 7] if eta else None,
        'price_cents': 999, 'upgraded': False,
    }
    for tracking, pin, eta in TRACKING_DATA
}

sessions={}
orders={}
notifications={}
BASE=(os.getenv('PUBLIC_BASE_URL') or os.getenv('RENDER_EXTERNAL_URL') or 'http://localhost:8000').rstrip('/')

@mcp.custom_route('/health', methods=['GET'])
async def health(request: Request):
    return JSONResponse({'status':'ok','mode':'demo'})

def authorized(token, tracking_number):
    s=sessions.get(token)
    return bool(s and s[0]==tracking_number and s[1]>time.time())

def error(message): return {'ok':False,'error':message}

@mcp.tool()
def verify_customer(tracking_number:str, verification_pin:str)->dict:
    """Verify a demo customer using tracking number and demo PIN. Returns a short-lived session token."""
    s=shipments.get(tracking_number)
    if not s or not hmac.compare_digest(s['pin'],verification_pin): return error('Verification failed; use human fallback.')
    token=secrets.token_urlsafe(24); sessions[token]=(tracking_number,time.time()+1800)
    return {'ok':True,'session_token':token,'expires_in_seconds':1800}

@mcp.tool()
def track_package(tracking_number:str, session_token:str)->dict:
    """Retrieve shipment status, location and current delivery ETA after verification."""
    if not authorized(session_token,tracking_number): return error('Verification required')
    s=shipments[tracking_number]
    return {'ok':True,'tracking_number':tracking_number,**{k:s[k] for k in ('status','location','eta')}}

@mcp.tool()
def check_expedited_delivery(tracking_number:str, session_token:str)->dict:
    """Check availability and authoritative price of the delivery upgrade."""
    if not authorized(session_token,tracking_number): return error('Verification required')
    s=shipments[tracking_number]
    return {'ok':True,'eligible':bool(s['expedited_eta']) and not s['upgraded'],'delivery_eta':s['expedited_eta'],'price_cents':s['price_cents'],'currency':'USD'}

@mcp.tool()
def generate_payment_link(tracking_number:str, session_token:str, customer_accepted:bool)->dict:
    """After explicit customer acceptance, create a simulated payment link. Never collect card details."""
    if not authorized(session_token,tracking_number): return error('Verification required')
    if not customer_accepted: return error('Explicit customer acceptance required')
    if shipments[tracking_number]['upgraded']: return error('Already upgraded')
    if not shipments[tracking_number]['expedited_eta']: return error('No expedited delivery available')
    existing=next((k for k,v in orders.items() if v['tracking_number']==tracking_number),None)
    oid=existing or secrets.token_urlsafe(18)
    if not existing: orders[oid]={'tracking_number':tracking_number,'amount_cents':shipments[tracking_number]['price_cents'],'status':'pending'}
    return {'ok':True,'payment_id':oid,'payment_url':f'{BASE}/demo-pay/{oid}','amount_cents':orders[oid]['amount_cents'],'currency':'USD','simulated':True}

@mcp.custom_route('/demo-pay/{payment_id}',methods=['GET','POST'])
async def demo_pay(request:Request):
    oid=request.path_params['payment_id']; o=orders.get(oid)
    if not o: return HTMLResponse('Unknown payment',status_code=404)
    if request.method=='POST':
        if o['status']=='pending': o['status']='paid'
        return HTMLResponse('Demo payment successful. No real money collected. Return to the AI Agent.')
    return HTMLResponse(f'<h1>Demo payment only</h1><p>USD {o["amount_cents"]/100:.2f}. No real money collected.</p><form method="post"><button>Simulate payment</button></form>')

@mcp.tool()
def verify_payment(tracking_number:str, session_token:str, payment_id:str)->dict:
    """Check payment status in the backend, not from the caller's statement."""
    if not authorized(session_token,tracking_number): return error('Verification required')
    o=orders.get(payment_id)
    if not o or o['tracking_number']!=tracking_number: return error('Invalid payment')
    return {'ok':True,'paid':o['status'] in ('paid','fulfilled'),'status':o['status'],'amount_cents':o['amount_cents'],'simulated':True}

@mcp.tool()
def confirm_delivery_upgrade(tracking_number:str, session_token:str, payment_id:str)->dict:
    """Fulfill a verified paid upgrade and record simulated revenue exactly once."""
    p=verify_payment(tracking_number,session_token,payment_id)
    if not p.get('paid'): return error('Verified payment required')
    o=orders[payment_id]; s=shipments[tracking_number]
    if o['status']!='fulfilled':
        if s['upgraded']: return error('Already upgraded; reconcile payment')
        s['eta']=s['expedited_eta']; s['upgraded']=True; o['status']='fulfilled'
    return {'ok':True,'delivery_eta':s['eta'],'sale_id':payment_id,'revenue_cents':o['amount_cents'],'currency':'USD','simulated':True}

@mcp.tool()
def send_confirmation(tracking_number:str, session_token:str, payment_id:str)->dict:
    """Record a simulated confirmation to the registered customer after fulfillment."""
    if not authorized(session_token,tracking_number): return error('Verification required')
    o=orders.get(payment_id)
    if not o or o['tracking_number']!=tracking_number or o['status']!='fulfilled': return error('Fulfillment required')
    notifications.setdefault(payment_id,f'{tracking_number}: delivery upgraded to {shipments[tracking_number]["eta"]}. USD {o["amount_cents"]/100:.2f} paid (demo).')
    return {'ok':True,'notification_status':'simulated_not_sent','message':notifications[payment_id]}

if __name__=='__main__': mcp.run(transport='streamable-http')
