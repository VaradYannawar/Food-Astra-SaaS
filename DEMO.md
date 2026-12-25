# Campus Craviings | Astra Info Tech

This is a public sales sandbox with fictional orders, simulated payments and temporary rooms. Do not use actual customer information or credentials.

## Deploy on Render

Place app.py, requirements.txt, index.html and render.yaml at the repository root. Use a Render Blueprint to read render.yaml. It selects a free Python web service in Singapore and generates DEMO_SECRET. For manual Web Service setup use the same build and start commands and generate DEMO_SECRET as a secret environment variable in Render. Use a single worker and a single instance because sessions are held in memory. Health check path is /health.

## Present

1. Open the deployed root URL for a new presentation. The browser switches to a private presenter URL containing a # fragment. Duplicate that tab for Kitchen, Waiter and Owner. Keep the full presenter URL private.
2. Choose Table QRs. Share only the QR or the Open customer link for Table 05. No shared Wi-Fi is required. Enable sound with a click on the kitchen and waiter tabs.
3. Place an order for a ₹99 coffee at the counter. Start cooking, mark ready, mark served and confirm ₹99. The sample collected total rises from ₹1,694 to ₹1,793. Try changing the price under Owner.
4. Owner → Reset demo restores the baseline and invalidates the customer links. Generate new links from Table QRs. Start a new room for each prospect.

Anyone with the root URL can run an independent demo. Table links limit actions to that table. The presenter link grants all demo staff controls. This demo uses no Supabase records. Restarts and free-tier sleep clear rooms. Rooms are also eligible for cleanup after two hours without activity. Maximum 100 rooms, 150 orders per room including samples. Close tabs after each presentation to stop polling.
