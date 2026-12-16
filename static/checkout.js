const cfg = document.getElementById('checkout-config').dataset;

// Tabs
  function showPayment(method) {
    if (method === 'card') {
      document.getElementById('card-section').style.display = 'block';
      document.getElementById('mpesa-section').style.display = 'none';
      document.getElementById('btn-card').classList.add('btn-primary');
      document.getElementById('btn-card').style.background = ''; // Reset inline
      document.getElementById('btn-mpesa').style.opacity = '0.7';
    } else {
      document.getElementById('card-section').style.display = 'none';
      document.getElementById('mpesa-section').style.display = 'block';
      document.getElementById('btn-card').classList.remove('btn-primary');
      document.getElementById('btn-card').style.background = 'var(--bg-card)';
      document.getElementById('btn-mpesa').style.opacity = '1';
    }
  }

  // Stripe
  var stripe = Stripe(cfg.key);
  var elements = stripe.elements();
  var style = {
    base: {
      color: "#ffffff",
      fontFamily: '"Poppins", sans-serif',
      fontSmoothing: "antialiased",
      fontSize: "16px",
      "::placeholder": {
        color: "#94a3b8"
      }
    },
    invalid: {
      color: "#ef4444",
      iconColor: "#ef4444"
    }
  };
  var card = elements.create("card", { style: style, hidePostalCode: true });
  card.mount("#card-element");

  // keep the card text readable in both themes
  new MutationObserver(function () {
    card.update({ style: { base: { color: getComputedStyle(document.body).getPropertyValue('--text-main').trim() } } });
  }).observe(document.body, { attributeFilter: ['data-theme'] });

  card.on('change', function (event) {
    var displayError = document.getElementById('card-errors');
    if (event.error) {
      displayError.textContent = event.error.message;
    } else {
      displayError.textContent = '';
    }
  });

  var form = document.getElementById('payment-form');
  form.addEventListener('submit', function (event) {
    event.preventDefault();

    stripe.confirmCardPayment(cfg.secret, {
      payment_method: {
        card: card,
        billing_details: {
          name: 'User ' + cfg.buyer
        }
      }
    }).then(function (result) {
      if (result.error) {
        var displayError = document.getElementById('card-errors');
        displayError.textContent = result.error.message;
      } else {
        if (result.paymentIntent.status === 'succeeded' || result.paymentIntent.status === 'requires_capture') {
          window.location.href = cfg.successUrl;
        }
      }
    });
  });

  // M-Pesa Logic
  document.getElementById('mpesa-submit').addEventListener('click', function () {
    const phone = document.getElementById('mpesa-phone').value;
    const statusDiv = document.getElementById('mpesa-status');
    const msg = document.getElementById('mpesa-msg');

    if (!phone) {
      alert("Please enter a phone number");
      return;
    }

    statusDiv.style.display = 'block';
    msg.textContent = "Initiating payment... Check your phone.";
    msg.style.color = "var(--text-main)";

    fetch(cfg.mpesaUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": cfg.csrf
      },
      body: JSON.stringify({ phone: phone })
    })
      .then(response => response.json())
      .then(data => {
        if (data.error) {
          msg.textContent = "Error: " + data.error;
          msg.style.color = "var(--danger)";
        } else {
          msg.textContent = "Request sent! Please check your phone to confirm.";
          // Start polling
          pollStatus();
        }
      })
      .catch(err => {
        msg.textContent = "System Error.";
        msg.style.color = "var(--danger)";
        console.error(err);
      });
  });

  function pollStatus() {
    let checks = 0;
    const interval = setInterval(() => {
      checks++;
      if (checks > 60) { // Timeout after ~2 mins
        clearInterval(interval);
        return;
      }

      fetch(cfg.statusUrl)
        .then(res => res.json())
        .then(data => {
          if (data.status === 'Paid') {
            clearInterval(interval);
            window.location.href = cfg.successUrl;
          }
        });
    }, 2000); // Check every 2s
  }
