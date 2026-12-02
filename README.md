# Render deployment — logistics revenue MCP
Demo only: fake shipment, simulated payment, no actual email or SMS. Public endpoint has no service-level authentication; do not use real customer data. State is in memory and resets on restart or free-tier sleep. Use one instance only.

1. Create a GitHub repository and upload server.py, requirements.txt, render.yaml and this README at its root.
2. Sign in to https://dashboard.render.com/ and select New > Blueprint. Connect the repository and deploy. Alternatively create a Python Web Service with build command `pip install -r requirements.txt`, start command `python server.py`, health check `/health`, and environment variable PYTHON_VERSION=3.11.11.
3. Copy the assigned HTTPS service URL. Append `/health` to check readiness and `/mcp` for Streamable HTTP MCP. Payment links automatically use RENDER_EXTERNAL_URL; optionally override with PUBLIC_BASE_URL (origin only).
4. In MCP Inspector connect using Streamable HTTP and the /mcp URL. List tools and call verify_customer with tracking_number TRK1006 and verification_pin 123461. Retain session_token. Call track_package, check_expedited_delivery, generate_payment_link (customer_accepted=true), open payment_url and click Simulate payment, then verify_payment, confirm_delivery_upgrade and send_confirmation. Pass tracking_number and session_token to each tool and payment_id to the last three. Expected simulated revenue: 999 cents USD.
5. Configure the Webex AI Agent with the HTTPS MCP URL if supported by your tenant and security requirements. The demo payment URL must be delivered to the customer through a separately configured channel; no email or SMS is sent by this server.

Free service may cold start and lose state. For production add authentication, rate limits, persistent storage, real payment and messaging integrations, and transaction concurrency controls. No live Render or Webex testing has been performed.


## Updated tracking data
20 records TRK1001–TRK1020, PINs 123456–123475, with source weekdays. TRK1001 has unknown ETA (JSON null) and cannot be upgraded. Use TRK1006 / 123461 for the Friday-to-Thursday $9.99 demo. Other known ETAs use a simulated one-day-earlier upgrade; status/location/price are demo defaults. All data resets on restart. Notifications and payments remain simulated.
