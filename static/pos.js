const productMap = new Map();
if (Array.isArray(window.INITIAL_POS_PRODUCTS)) {
  window.INITIAL_POS_PRODUCTS.forEach((p) => productMap.set(p.product_id, p));
}

const cart = new Map(); // product_id -> { product_id, name, unit_price, stock_qty, quantity }
let activeCategory = '';

function showPosFeedback(message, type = 'danger') {
  const box = document.getElementById('posFeedback');
  box.style.display = 'flex';
  box.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
  setTimeout(() => {
    box.style.display = 'none';
  }, 4500);
}

function addToCart(productId, qty = 1) {
  const product = productMap.get(productId);
  if (!product) {
    showPosFeedback('Product not found in catalog.', 'danger');
    return;
  }
  if (product.stock_qty <= 0) {
    showPosFeedback(`'${product.name}' is currently out of stock.`, 'warning');
    return;
  }

  const existing = cart.get(productId);
  const nextQty = existing ? existing.quantity + qty : qty;
  if (nextQty > product.stock_qty) {
    showPosFeedback(
      `Only ${product.stock_qty} unit(s) of '${product.name}' available in stock.`,
      'warning'
    );
    return;
  }

  cart.set(productId, {
    product_id: product.product_id,
    name: product.name,
    unit_price: Number(product.unit_price),
    stock_qty: Number(product.stock_qty),
    quantity: nextQty,
  });
  renderCart();
}

function updateCartQty(productId, delta) {
  const item = cart.get(productId);
  if (!item) return;

  const nextQty = item.quantity + delta;
  if (nextQty <= 0) {
    cart.delete(productId);
  } else if (nextQty > item.stock_qty) {
    showPosFeedback(`Cannot exceed available stock (${item.stock_qty}) for '${item.name}'.`, 'warning');
    return;
  } else {
    item.quantity = nextQty;
  }
  renderCart();
}

function removeFromCart(productId) {
  cart.delete(productId);
  renderCart();
}

function clearCart() {
  cart.clear();
  document.getElementById('discountInput').value = 0;
  renderCart();
}

function renderCart() {
  const container = document.getElementById('cartItemsList');
  if (cart.size === 0) {
    container.innerHTML = `
      <p style="color:var(--text-muted); font-size:0.88rem; text-align:center; padding:1.5rem 0;">
        No items added yet. Scan a barcode or click "+ Add to Bill".
      </p>`;
    updateTotals(0);
    return;
  }

  let html = '';
  let subtotal = 0;
  cart.forEach((item) => {
    const lineTotal = item.unit_price * item.quantity;
    subtotal += lineTotal;
    html += `
      <div class="cart-row">
        <div style="flex:1; min-width:0;">
          <div style="font-weight:600; font-size:0.88rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
            ${item.name}
          </div>
          <div style="font-size:0.78rem; color:var(--text-muted);" class="tabular-nums">
            ₹${item.unit_price.toFixed(2)} &times; ${item.quantity} = <strong>₹${lineTotal.toFixed(2)}</strong>
          </div>
        </div>
        <div style="display:flex; align-items:center; gap:0.4rem;">
          <div class="qty-stepper">
            <button type="button" onclick="updateCartQty(${item.product_id}, -1)">-</button>
            <span class="tabular-nums">${item.quantity}</span>
            <button type="button" onclick="updateCartQty(${item.product_id}, 1)">+</button>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" onclick="removeFromCart(${item.product_id})" title="Remove">&times;</button>
        </div>
      </div>`;
  });

  container.innerHTML = html;
  updateTotals(subtotal);
}

function updateTotals(subtotal) {
  let discountPct = parseFloat(document.getElementById('discountInput').value || '0');
  if (isNaN(discountPct) || discountPct < 0) discountPct = 0;
  if (discountPct > 100) discountPct = 100;

  const discountAmt = subtotal * (discountPct / 100);
  const grandTotal = Math.max(subtotal - discountAmt, 0);

  document.getElementById('cartSubtotal').textContent = `₹${subtotal.toFixed(2)}`;
  document.getElementById('cartDiscount').textContent = `-₹${discountAmt.toFixed(2)}`;
  document.getElementById('cartTotal').textContent = `₹${grandTotal.toFixed(2)}`;
}

function filterPosProducts() {
  const query = document.getElementById('posSearchInput').value.trim().toLowerCase();
  const cards = document.querySelectorAll('.pos-item-card');
  cards.forEach((card) => {
    const name = card.dataset.name.toLowerCase();
    const cat = card.dataset.category;
    const barcode = (card.dataset.barcode || '').toLowerCase();
    const matchesSearch = !query || name.includes(query) || cat.toLowerCase().includes(query) || barcode.includes(query);
    const matchesCat = !activeCategory || cat === activeCategory;
    card.style.display = matchesSearch && matchesCat ? 'flex' : 'none';
  });
}

document.getElementById('posSearchInput').addEventListener('input', filterPosProducts);

document.getElementById('discountInput').addEventListener('input', () => {
  let subtotal = 0;
  cart.forEach((item) => {
    subtotal += item.unit_price * item.quantity;
  });
  updateTotals(subtotal);
});

document.querySelectorAll('#categoryPills .cat-pill').forEach((btn) => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#categoryPills .cat-pill').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    activeCategory = btn.dataset.category || '';
    filterPosProducts();
  });
});

document.getElementById('barcodeInput').addEventListener('keydown', async (e) => {
  if (e.key !== 'Enter') return;
  e.preventDefault();
  const code = e.target.value.trim();
  if (!code) return;

  try {
    const res = await fetch(`/billing/api/search?barcode=${encodeURIComponent(code)}`);
    const data = await res.json();
    if (!res.ok || !data.found || !data.products.length) {
      showPosFeedback(data.message || `No product found for barcode '${code}'.`, 'warning');
      return;
    }
    const p = data.products[0];
    productMap.set(p.product_id, p);
    addToCart(p.product_id, 1);
    e.target.value = '';
  } catch (err) {
    showPosFeedback('Barcode lookup failed. Please try searching by name.', 'danger');
  }
});

async function completeSale() {
  if (cart.size === 0) {
    showPosFeedback('Please add at least one product before completing the sale.', 'warning');
    return;
  }

  const discountVal = parseFloat(document.getElementById('discountInput').value || '0');
  if (isNaN(discountVal) || discountVal < 0 || discountVal > 100) {
    showPosFeedback('Discount must be between 0% and 100%.', 'danger');
    return;
  }

  const btn = document.getElementById('checkoutBtn');
  btn.disabled = true;
  btn.textContent = 'Processing...';

  const items = Array.from(cart.values()).map((i) => ({
    product_id: i.product_id,
    quantity: i.quantity,
  }));

  try {
    const res = await fetch('/billing/checkout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items, discount_percent: discountVal }),
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showPosFeedback(data.error || 'Checkout failed.', 'danger');
      btn.disabled = false;
      btn.textContent = 'Complete Sale & Generate Receipt';
      return;
    }
    window.location.href = data.receipt_url;
  } catch (err) {
    showPosFeedback('Network error while completing sale.', 'danger');
    btn.disabled = false;
    btn.textContent = 'Complete Sale & Generate Receipt';
  }
}
