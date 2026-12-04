# Logistics Revenue MCP V6
Demo only. Eight custom MCP tools plus native Webex webex-email-message (configured separately). All 20 V5 shipment records unchanged. No real payments or native email calls from Python.

## Deploy
Replace server.py, requirements.txt and render.yaml in your existing repository. Deploy latest commit on Render. GET /health must report version 6. Refresh Webex MCP tool definitions (remove stale definitions if needed), enable capture_customer_email, and replace AI Agent instructions with AI_AGENT_INSTRUCTIONS.txt (4801 Unicode characters). Configure an approved fixed sender in webex-email-message. No sender discovery tool required. The existing MCP endpoint is /mcp.

## Workflow
verify_customer → track_package → check_expedited_delivery → explicit upgrade consent → read back normalized email and obtain confirmation → capture_customer_email(tracking_number, session_token, customer_email, email_confirmed=true) → require email_saved=true → generate_payment_link(tracking_number, session_token, customer_accepted=true) → native email submission using returned email payload → customer opens link and POSTs simulated payment → verify_payment → confirm_delivery_upgrade → send_confirmation → native email submission using returned payload.

All four capture inputs and all three payment inputs are required. Missing required fields can be rejected by the MCP SDK before Python executes; inspect Webex tool invocation logs for those failures. Application logs contain error codes and field names, not input values. Do not enable verbose payload logging in production. Email storage is per authenticated session; after expiry reverify and reconfirm email. A pending order cannot be redirected to a different email; escalate. Payment and fulfillment are idempotent for sequential retries. Native email submission state is managed by the agent, not Python.

## Test
Run python test_workflow.py. Test credentials TRK1006 / 123461, Friday to Thursday, USD 9.99. TEST_RESULTS.txt records local tests using a stub registration layer because the MCP SDK could not be installed in the build environment. Actual MCP transport/schema validation, live Render and Webex email submission are not tested. Test with a real authorized recipient in your tenant. All state is in memory and lost on restart; single-process demo only, not production-safe (no persistent storage, rate limits or concurrency guarantees). The payment URL is a bearer link for simulated payment only.
