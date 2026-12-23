let cart = [];
let customerLat = "";
let customerLng = "";

document.addEventListener("DOMContentLoaded", () => {
    const heroSlides = document.querySelectorAll(".hero-slider img");
    if (heroSlides.length > 1) {
        let idx = 0;
        setInterval(() => {
            heroSlides[idx].classList.remove("active");
            idx = (idx + 1) % heroSlides.length;
            heroSlides[idx].classList.add("active");
        }, 3200);
    }

    document.querySelectorAll(".card-slider").forEach((slider, sIdx) => {
        const imgs = slider.querySelectorAll("img");
        if (imgs.length > 1) {
            let current = 0;
            setInterval(() => {
                imgs[current].classList.remove("active");
                current = (current + 1) % imgs.length;
                imgs[current].classList.add("active");
            }, 2800 + sIdx * 400);
        }
    });
});

function addToCart(id, name, price, selectId) {
    const scent = document.getElementById(selectId).value;
    const key = `${id}-${scent}`;
    const existing = cart.find(item => item.key === key);
    if (existing) {
        existing.qty += 1;
    } else {
        cart.push({ key, id, name, price, scent, qty: 1 });
    }
    updateCartUI();
    openCart();
}

function changeQty(key, delta) {
    const item = cart.find(i => i.key === key);
    if (!item) return;
    item.qty += delta;
    if (item.qty <= 0) {
        cart = cart.filter(i => i.key !== key);
    }
    updateCartUI();
}

function updateCartUI() {
    const countEl = document.getElementById("cart-count");
    const itemsEl = document.getElementById("cart-items");
    const totalEl = document.getElementById("cart-total");

    const totalQty = cart.reduce((sum, i) => sum + i.qty, 0);
    const totalPrice = cart.reduce((sum, i) => sum + i.price * i.qty, 0);

    countEl.textContent = totalQty;
    totalEl.textContent = totalPrice.toLocaleString() + "/=";

    if (cart.length === 0) {
        itemsEl.innerHTML = "<p style='color:#a1a1aa;'>Kikapu chako hakina perfume bado.</p>";
        return;
    }

    itemsEl.innerHTML = cart.map(item => `
        <div class="cart-item">
            <div>
                <strong>${item.name}</strong><br>
                <small style="color:#d4af37;">Harufu: ${item.scent}</small><br>
                <small>${(item.price * item.qty).toLocaleString()}/=</small>
            </div>
            <div class="qty-controls">
                <button onclick="changeQty('${item.key}', -1)">-</button>
                <span style="margin:0 8px;">${item.qty}</span>
                <button onclick="changeQty('${item.key}', 1)">+</button>
            </div>
        </div>
    `).join("");
}

function openCart() {
    document.getElementById("cart-modal").style.display = "flex";
}

function closeCart() {
    document.getElementById("cart-modal").style.display = "none";
}

function captureGPS() {
    const statusEl = document.getElementById("gps-status");
    if (!navigator.geolocation) {
        statusEl.textContent = "Kivinjari chako hakina GPS. Tafadhali andika mtaa wako kwa ufasaha.";
        return;
    }
    statusEl.textContent = "Inatafuta location yako ya Dar es Salaam...";
    navigator.geolocation.getCurrentPosition(
        (pos) => {
            customerLat = pos.coords.latitude.toFixed(6);
            customerLng = pos.coords.longitude.toFixed(6);
            statusEl.textContent = `Location imepatikana! (${customerLat}, ${customerLng})`;
            statusEl.style.color = "#4ade80";
        },
        () => {
            statusEl.textContent = "Ruhusa ya GPS imekataliwa. Andika mtaa wako hapa chini.";
            statusEl.style.color = "#f87171";
        }
    );
}

async function submitOrder(event) {
    event.preventDefault();
    if (cart.length === 0) {
        alert("Tafadhali chagua angalau perfume moja kwanza.");
        return;
    }

    const name = document.getElementById("cust-name").value.trim();
    const phone = document.getElementById("cust-phone").value.trim();
    const area = document.getElementById("cust-area").value.trim();
    const payRef = document.getElementById("pay-ref").value.trim();
    const totalAmount = cart.reduce((sum, i) => sum + i.price * i.qty, 0);

    const res = await fetch("/api/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            customer_name: name,
            customer_phone: phone,
            delivery_area: area,
            payment_ref: payRef,
            items: cart,
            total_amount: totalAmount,
            gps_lat: customerLat,
            gps_lng: customerLng
        })
    });

    const data = await res.json();
    if (!data.ok) {
        alert(data.message || "Kuna tatizo limetokea.");
        return;
    }

    const waText = encodeURIComponent(
        `Habari FRATE SCENT! Nimemaliza kulipia oda yangu.\n` +
        `Namba ya Oda: ${data.order_code}\n` +
        `Jina: ${name}\n` +
        `Simu: ${phone}\n` +
        `Oda: ${data.items_summary}\n` +
        `Kiasi Nilicholipa (Lipa Namba 22291424): ${totalAmount.toLocaleString()}/=\n` +
        `Uthibitisho wa Muamala: ${payRef}\n` +
        `Mtaa (Dar): ${area}\n` +
        `GPS Location: ${data.gps_link}`
    );

    const waUrl = `https://wa.me/255764446513?text=${waText}`;

    document.getElementById("checkout-section").style.display = "none";
    const successBox = document.getElementById("payment-success-box");
    successBox.style.display = "block";
    successBox.innerHTML = `
        <h3 style="color:#4ade80; margin-bottom:8px;">Malipo Yamepokelewa! (${data.order_code})</h3>
        <p style="font-size:0.92rem; color:#e4e4e7;">
            Asante <strong>${name}</strong>! Oda yako imehifadhiwa. Sasa bonyeza kitufe hapa chini ili kuwasiliana nasi moja kwa moja WhatsApp na kutuma location yako ya Dar es Salaam kwa Free Delivery:
        </p>
        <a href="${waUrl}" target="_blank" class="whatsapp-unlock">
            Tuma Oda & Location WhatsApp (0764 446 513)
        </a>
    `;

    cart = [];
    updateCartUI();
}
