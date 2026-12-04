import os, secrets, time, hmac, re
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

mcp = FastMCP('logistics_revenue_mcp', host='0.0.0.0', port=int(os.getenv('PORT','8000')), stateless_http=True, json_response=True)
# Sample tracking records transcribed from the supplied table.
# TRK1001 has no ETA in the source; do not invent one.
TRACKING_DATA = [
    ('TRK1001', '123456', None),
    ('TRK1002', '123457', 'Monday'),
    ('TRK1003', '123458', 'Tuesday'),
    ('TRK1004', '123459', 'Wednesday'),
    ('TRK1005', '123460', 'Thursday'),
    ('TRK1006', '123461', 'Friday'),
    ('TRK1007', '123462', 'Saturday'),
    ('TRK1008', '123463', 'Sunday'),
    ('TRK1009', '123464', 'Monday'),
    ('TRK1010', '123465', 'Tuesday'),
    ('TRK1011', '123466', 'Wednesday'),
    ('TRK1012', '123467', 'Thursday'),
    ('TRK1013', '123468', 'Friday'),
    ('TRK1014', '123469', 'Saturday'),
    ('TRK1015', '123470', 'Sunday'),
    ('TRK1016', '123471', 'Monday'),
    ('TRK1017', '123472', 'Tuesday'),
    ('TRK1018', '123473', 'Wednesday'),
    ('TRK1019', '123474', 'Thursday'),
    ('TRK1020', '123475', 'Friday'),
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
    return JSONResponse({'status':'ok','mode':'demo','version':'5'})

def normalize_tracking(value: str) -> str:
    value = re.sub(r'[\s-]+', '', value).upper()
    if re.fullmatch(r'10(?:0[1-9]|1[0-9]|20)', value):
        value = 'TRK' + value
    return value

def normalize_pin(value: str) -> str:
    return re.sub(r'[\s-]+', '', value)

def authorized(token, tracking_number):
    s=sessions.get(token)
    return bool(s and s[0]==tracking_number and s[1]>time.time())

def error(message): return {'ok':False,'error':message}

@mcp.tool()
def verify_customer(tracking_number:str, verification_pin:str)->dict:
    """Verify a demo customer using tracking number and demo PIN. Returns a short-lived session token."""
    tracking_number = normalize_tracking(tracking_number)
    verification_pin = normalize_pin(verification_pin)
    if not re.fullmatch(r'[0-9]{6}', verification_pin): return error('Verification failed; use human fallback.')
    s=shipments.get(tracking_number)
    if not s or not hmac.compare_digest(s['pin'],verification_pin): return error('Verification failed; use human fallback.')
    token=secrets.token_urlsafe(24); sessions[token]=(tracking_number,time.time()+1800)
    return {'ok':True,'session_token':token,'expires_in_seconds':1800,'tracking_number':tracking_number}

@mcp.tool()
def track_package(tracking_number:str, session_token:str)->dict:
    """Retrieve shipment status, location and current delivery ETA after verification."""
    tracking_number = normalize_tracking(tracking_number)
    if not authorized(session_token,tracking_number): return error('Verification required')
    s=shipments[tracking_number]
    return {'ok':True,'tracking_number':tracking_number,**{k:s[k] for k in ('status','location','eta')}}

@mcp.tool()
def check_expedited_delivery(tracking_number:str, session_token:str)->dict:
    """Check availability and authoritative price of the delivery upgrade."""
    tracking_number = normalize_tracking(tracking_number)
    if not authorized(session_token,tracking_number): return error('Verification required')
    s=shipments[tracking_number]
    return {'ok':True,'eligible':bool(s['expedited_eta']) and not s['upgraded'],'delivery_eta':s['expedited_eta'],'price_cents':s['price_cents'],'currency':'USD'}

def explicit_yes(value):
    return value is True or (isinstance(value, str) and value.strip().lower() in ('true', 'yes'))

def normalize_email(value):
    if not isinstance(value, str): return ''
    value = value.strip()
    if '\r' in value or '\n' in value: return ''
    value = re.sub(r'\s+at\s+', '@', value, flags=re.I)
    value = re.sub(r'\s+dot\s+', '.', value, flags=re.I)
    value = re.sub(r'\s*([@.])\s*', r'\1', value)
    if '@' in value:
        local, domain = value.rsplit('@', 1)
        value = local + '@' + domain.lower()
    return value

def payment_error(code, message, recovery):
    return {'ok': False, 'error_code': code, 'error': message,
            'recovery_instruction': recovery, 'payment_created': False}

@mcp.tool()
def generate_payment_link(tracking_number:str, session_token:str, customer_accepted:bool | str | None=None, customer_email:str | None=None, email_confirmed:bool | str | None=None)->dict:
    """Supply all five fields: tracking_number, session_token, customer_accepted=true after consent, customer_email=actual confirmed address, email_confirmed=true after explicit confirmation. Missing fields return recovery instructions, never create a payment. Send returned email via webex-email-message separately."""
    tracking_number = normalize_tracking(tracking_number)
    if not authorized(session_token,tracking_number): return error('Verification required')
    if not explicit_yes(customer_accepted): return payment_error('CONSENT_REQUIRED','Explicit customer acceptance required','Obtain upgrade consent and retry with all five fields.')
    if shipments[tracking_number]['upgraded']: return error('Already upgraded')
    if not shipments[tracking_number]['expedited_eta']: return error('No expedited delivery available')
    if not customer_email or not customer_email.strip():
        return payment_error('EMAIL_MISSING','Customer email address missing','Ask for a working email, read it back, obtain confirmation and retry with all five fields.')
    customer_email=normalize_email(customer_email)
    if len(customer_email)>254 or not re.fullmatch(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+",customer_email) or '..' in customer_email or customer_email.startswith('.') or customer_email.split('@')[0].endswith('.') or len(customer_email.split('@')[0])>64 or any(not label or len(label)>63 or label.startswith('-') or label.endswith('-') for label in customer_email.split('@')[-1].split('.')):
        return payment_error('EMAIL_INVALID','Invalid email address format','Recapture and confirm the complete email address, then retry with all five fields.')
    if not explicit_yes(email_confirmed):
        return payment_error('EMAIL_CONFIRMATION_REQUIRED','Explicit email confirmation missing','Read back the normalized email, wait for explicit confirmation and retry with email_confirmed=true and all other fields.')
    existing=next((k for k,v in orders.items() if v['tracking_number']==tracking_number),None)
    oid=existing or secrets.token_urlsafe(18)
    s=shipments[tracking_number]
    if not existing:
        orders[oid]={'tracking_number':tracking_number,'amount_cents':s['price_cents'],'status':'pending','customer_email':customer_email,'original_eta':s['eta'],'expedited_eta':s['expedited_eta']}
    o=orders[oid]
    if o['customer_email'] != customer_email: return error('Existing payment uses a different email; escalate for assistance')
    if o['status'] != 'pending': return error('Payment already completed; verify existing payment')
    url=f'{BASE}/demo-pay/{oid}'
    body=(f"Dear Customer,\n\nYour package {tracking_number} is eligible for expedited delivery.\n"
          f"Original delivery: {o['original_eta']}\nProposed delivery: {o['expedited_eta']}\n"
          f"Upgrade amount: USD {o['amount_cents']/100:.2f}\n\nComplete demo payment: {url}\n\n"
          "No real money will be collected. Delivery will be updated after payment verification.\n\nLogistics Customer Support")
    return {'ok':True,'payment_id':oid,'payment_url':url,'amount_cents':o['amount_cents'],'currency':'USD','simulated':True,'email_status':'prepared_not_sent','email':{'recipient':customer_email,'subject':f'Complete delivery upgrade - {tracking_number}','body':body,'content_type':'text/plain','reference':f'{oid}:payment'}}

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
    tracking_number = normalize_tracking(tracking_number)
    if not authorized(session_token,tracking_number): return error('Verification required')
    o=orders.get(payment_id)
    if not o or o['tracking_number']!=tracking_number: return error('Invalid payment')
    return {'ok':True,'paid':o['status'] in ('paid','fulfilled'),'status':o['status'],'amount_cents':o['amount_cents'],'simulated':True}

@mcp.tool()
def confirm_delivery_upgrade(tracking_number:str, session_token:str, payment_id:str)->dict:
    """Fulfill a verified paid upgrade and record simulated revenue exactly once."""
    tracking_number = normalize_tracking(tracking_number)
    p=verify_payment(tracking_number,session_token,payment_id)
    if not p.get('paid'): return error('Verified payment required')
    o=orders[payment_id]; s=shipments[tracking_number]
    if o['status']!='fulfilled':
        if s['upgraded']: return error('Already upgraded; reconcile payment')
        s['eta']=s['expedited_eta']; s['upgraded']=True; o['status']='fulfilled'
    return {'ok':True,'delivery_eta':s['eta'],'original_eta':o['original_eta'],'customer_email':o['customer_email'],'sale_id':payment_id,'revenue_cents':o['amount_cents'],'currency':'USD','simulated':True}

@mcp.tool()
def send_confirmation(tracking_number:str, session_token:str, payment_id:str)->dict:
    """Prepare confirmation email only after fulfillment. Invoke native webex-email-message separately. This tool does not send email."""
    tracking_number = normalize_tracking(tracking_number)
    if not authorized(session_token,tracking_number): return error('Verification required')
    o=orders.get(payment_id)
    if not o or o['tracking_number']!=tracking_number or o['status']!='fulfilled': return error('Fulfillment required')
    body=(f"Dear Customer,\n\nYour expedited delivery is confirmed.\nTracking number: {tracking_number}\n"
          f"Original delivery: {o['original_eta']}\nNew delivery: {o['expedited_eta']}\n"
          f"Amount: USD {o['amount_cents']/100:.2f}\nTransaction reference: {payment_id}\n"
          "Payment status: Successful (demo). No real money collected.\n\nLogistics Customer Support")
    email=notifications.setdefault(payment_id,{'recipient':o['customer_email'],'subject':f'Delivery upgrade confirmed - {tracking_number}','body':body,'content_type':'text/plain','reference':f'{payment_id}:confirmation'})
    return {'ok':True,'notification_status':'prepared_not_sent','email':email,'simulated_payment':True}

if __name__=='__main__': mcp.run(transport='streamable-http')
