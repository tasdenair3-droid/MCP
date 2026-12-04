# Logistics Revenue MCP V5
Demo only. Seven custom tools; one native email tool: webex-email-message. No sender discovery. All 20 original TRK records, PINs and ETAs preserved. Python normalizes tracking IDs (case, spaces, hyphens, four-digit shorthand) across all seven tools, and PIN spaces/hyphens at verification. Seven-digit IDs are not supported.

## Deployment
Replace server.py in existing GitHub repository, deploy latest commit on Render, check /health returns version 5, refresh MCP tools at /mcp. For fresh deployment use included render.yaml and requirements.txt. Set PUBLIC_BASE_URL to public HTTPS service if RENDER_EXTERNAL_URL is unavailable.

## Webex configuration
Keep webex-email-message as the only native messaging action. Disable other messaging actions if the UI permits. Configure an approved Webex Connect Email Asset sender directly in the native tool or its fixed input mapping; if the tool requires a sender identifier, obtain it from the administrator/configuration, not runtime discovery. Paste AI_AGENT_INSTRUCTIONS.txt into the agent. Map returned email.recipient, subject, body, content_type and reference to supported native fields. Exact Cisco schema and fixed sender configuration are tenant-specific and unverified. Python prepares payloads only; Webex sends them. Track email submission and deduplication in orchestration.

## Test
Use TRK1006 (or 1006 or trk 1006), PIN 123461, Friday to Thursday, USD 9.99 simulated. Confirm an authorized working recipient, send payment email, open URL and click Simulate payment, verify payment, fulfill, prepare and send confirmation email. No real money collected. State resets on restart; do not use real shipment data. Production needs authentication, durable state, rate limiting and verified recipient authorization.

## V5 email recovery
Missing consent/email/confirmation returns structured error_code and recovery_instruction. Safe defaults allow recovery responses, not payment creation without consent. Spoken at/dot and separator spacing normalized. Explicit true/yes strings or Boolean true accepted. Refresh schema and instructions.
