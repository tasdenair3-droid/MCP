# Logistics Revenue MCP V3
All 20 tracking identifiers are now seven-digit digit-only strings (2002001–2002020). PINs and expected delivery days are unchanged. All seven MCP tools retain their original schemas and logic. 2002001 has unknown ETA and is not eligible for an upgrade.

## Deploy
Replace server.py in the existing GitHub repository and deploy the latest commit on Render. For a new deployment, use the included render.yaml Blueprint or a Python web service with `pip install -r requirements.txt`, `python server.py`, and `/health` as health check. Local run: install requirements and run python server.py. MCP endpoint: /mcp (Streamable HTTP).

## Test
Use tracking_number "2002006" and verification_pin "123461" in verify_customer. Keep the returned session_token. Call track_package, check_expedited_delivery, generate_payment_link with customer_accepted=true after consent, open the returned payment URL and simulate payment, then call verify_payment, confirm_delivery_upgrade and send_confirmation. Pass the tracking number and token to all subsequent tools and payment_id to the last three. Expected Friday to Thursday upgrade, USD 9.99 simulated revenue. Tracking identifiers are strings to preserve existing MCP tool schemas.

Demo only: in-memory data resets on restart. Payment and notifications are simulated, no real money or email is sent. Do not expose real customer data; production requires service authentication, persistent storage, rate limits and real payment and notification integrations. Live Render/Webex execution has not been verified.
