const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'X-Content-Type-Options': 'nosniff',
      'X-Frame-Options': 'DENY',
      'Referrer-Policy': 'strict-origin-when-cross-origin',
    },
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: 'Malformed JSON' }, 400);
  }

  const email = String(body?.email || '').trim().toLowerCase();
  const stack = String(body?.stack || '').trim().slice(0, 120);
  if (!EMAIL_RE.test(email)) {
    return json({ error: 'Please enter a valid email address.' }, 400);
  }

  const record = {
    email,
    stack,
    created_at: new Date().toISOString(),
  };

  // Optional: forward lead to Discord/Slack/Telegram webhook if configured
  if (env.LEAD_WEBHOOK_URL) {
    const text = `💰 New BountyPulse Pro Lead: ${email} | Stack: ${stack || 'N/A'}`;
    try {
      await fetch(env.LEAD_WEBHOOK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: text, text, lead: record }),
      });
    } catch {
      // Non-fatal: still return checkout link to user
    }
  }

  const checkoutUrl = (env.CHECKOUT_URL || env.PAYPAL_CHECKOUT_URL || env.STRIPE_CHECKOUT_URL || '').trim() || null;
  return json({ ok: true, checkout_url: checkoutUrl });
}
