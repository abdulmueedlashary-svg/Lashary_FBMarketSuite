// =============================================================
// OmniSeller by Lashary Softwares — Product Site Logic
// Awwwards / MotionSites 2026 Interactive Architecture
// =============================================================

const PRICING_DATA = {
  starter: {
    usd: { amount: '5', symbol: '$', cycle: '/ month' },
    pkr: { amount: '1,600', symbol: 'Rs. ', cycle: '/ month' }
  },
  growth: {
    usd: { amount: '10', symbol: '$', cycle: '/ month' },
    pkr: { amount: '2,500', symbol: 'Rs. ', cycle: '/ month' }
  },
  professional: {
    usd: { amount: '19', symbol: '$', cycle: '/ month' },
    pkr: { amount: '4,500', symbol: 'Rs. ', cycle: '/ month' }
  },
  scale: {
    usd: { amount: '39', symbol: '$', cycle: '/ month' },
    pkr: { amount: '8,500', symbol: 'Rs. ', cycle: '/ month' }
  }
};

let currentCurrency = 'usd';

function updateCurrency(curr) {
  currentCurrency = curr;

  // Toggle active button states
  document.querySelectorAll('.toggle-option').forEach((btn) => {
    if (btn.getAttribute('data-curr') === curr) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  // Update card prices
  for (const [tier, data] of Object.entries(PRICING_DATA)) {
    const card = document.getElementById(`pricing-${tier}`);
    if (card) {
      const symEl = card.querySelector('.price-currency');
      const amtEl = card.querySelector('.price-amount');
      const cycEl = card.querySelector('.price-cycle');
      if (symEl) symEl.textContent = data[curr].symbol;
      if (amtEl) amtEl.textContent = data[curr].amount;
      if (cycEl) cycEl.textContent = data[curr].cycle;
    }
  }

  // Also update ROI calculator currency symbol
  updateRoiCalculator();
}

// Currency Toggle Events
document.querySelectorAll('.toggle-option').forEach((btn) => {
  btn.addEventListener('click', () => {
    const curr = btn.getAttribute('data-curr');
    if (curr) updateCurrency(curr);
  });
});

// FAQ Accordion
document.querySelectorAll('.faq-item').forEach((item) => {
  item.addEventListener('click', () => {
    const isOpen = item.classList.contains('active');
    document.querySelectorAll('.faq-item').forEach((i) => i.classList.remove('active'));
    if (!isOpen) item.classList.add('active');
  });
});

// Showcase Tab Switching
document.querySelectorAll('.showcase-tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.getAttribute('data-target');
    if (!target) return;

    document.querySelectorAll('.showcase-tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.showcase-pane').forEach((p) => p.classList.remove('active'));

    btn.classList.add('active');
    const pane = document.getElementById(target);
    if (pane) pane.classList.add('active');
  });
});

// =============================================================
// 1. MotionSites Interactive 60fps Ambient Particle Canvas
// =============================================================
(function initAmbientCanvas() {
  const canvas = document.getElementById('ambient-canvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  const particles = [];
  const PARTICLE_COUNT = Math.min(65, Math.floor(window.innerWidth / 20));
  let mouse = { x: -1000, y: -1000, radius: 140 };

  window.addEventListener('resize', () => {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;
  });

  window.addEventListener('mousemove', (e) => {
    mouse.x = e.clientX;
    mouse.y = e.clientY;
  });

  window.addEventListener('mouseleave', () => {
    mouse.x = -1000;
    mouse.y = -1000;
  });

  const randomSample = new Uint32Array(1);
  const randomUnit = () => window.crypto.getRandomValues(randomSample)[0] / 2 ** 32;

  class Particle {
    constructor() {
      this.reset();
    }
    reset() {
      this.x = randomUnit() * width;
      this.y = randomUnit() * height;
      this.vx = (randomUnit() - 0.5) * 0.45;
      this.vy = (randomUnit() - 0.5) * 0.45;
      this.radius = randomUnit() * 1.8 + 0.8;
      // Orange & Violet subtle ambient sparks
      this.color = randomUnit() > 0.4 ? 'rgba(240, 106, 56, ' : 'rgba(168, 85, 247, ';
      this.baseAlpha = randomUnit() * 0.35 + 0.15;
    }
    update() {
      this.x += this.vx;
      this.y += this.vy;

      if (this.x < 0) this.x = width;
      if (this.x > width) this.x = 0;
      if (this.y < 0) this.y = height;
      if (this.y > height) this.y = 0;

      // Mouse gentle repulsion
      const dx = mouse.x - this.x;
      const dy = mouse.y - this.y;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < mouse.radius && dist > 0) {
        const force = (mouse.radius - dist) / mouse.radius;
        this.x -= (dx / dist) * force * 1.8;
        this.y -= (dy / dist) * force * 1.8;
      }
    }
    draw() {
      ctx.beginPath();
      ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
      ctx.fillStyle = this.color + this.baseAlpha + ')';
      ctx.fill();
    }
  }

  for (let i = 0; i < PARTICLE_COUNT; i++) {
    particles.push(new Particle());
  }

  function render() {
    ctx.clearRect(0, 0, width, height);

    // Draw connection lines
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < 110) {
          const alpha = (1 - dist / 110) * 0.12;
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = `rgba(240, 106, 56, ${alpha})`;
          ctx.lineWidth = 0.75;
          ctx.stroke();
        }
      }
    }

    // Update and draw particles
    for (let p of particles) {
      p.update();
      p.draw();
    }

    requestAnimationFrame(render);
  }

  render();
})();

// =============================================================
// 2. Linear / MotionSites Spotlight Cursor Illumination
// =============================================================
document.querySelectorAll('.spotlight-card').forEach((card) => {
  card.addEventListener('mousemove', (e) => {
    const rect = card.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    card.style.setProperty('--mouse-x', `${x}px`);
    card.style.setProperty('--mouse-y', `${y}px`);
  });
});

// =============================================================
// 3. Interactive Velocity & ROI Scale Calculator
// =============================================================
function updateRoiCalculator() {
  const slider = document.getElementById('roi-slider');
  if (!slider) return;

  const accounts = parseInt(slider.value, 10) || 5;

  // Real formula metrics:
  // 50x Thunder Blast allows 50 listings per ID/day comfortably
  const dailyDrafts = accounts * 50;
  // Estimated buyer inquiries / leads per month
  const monthlyLeads = accounts * 120;
  // Estimated affiliate / gross revenue value
  const isPkr = currentCurrency === 'pkr';
  const usdRate = 280; // approximate USD to PKR conversion for projection display

  const baseUsdVal = accounts * 320; // conservative $320 value generated per active account
  const formattedRev = isPkr
    ? 'Rs. ' + (baseUsdVal * usdRate).toLocaleString()
    : '$' + baseUsdVal.toLocaleString();

  const accValEl = document.getElementById('roi-accounts-val');
  const draftsEl = document.getElementById('roi-daily-drafts');
  const leadsEl = document.getElementById('roi-monthly-inquiries');
  const revEl = document.getElementById('roi-est-revenue');
  const recPlanEl = document.getElementById('roi-recommended-plan');

  if (accValEl) accValEl.textContent = accounts;
  if (draftsEl) draftsEl.textContent = dailyDrafts.toLocaleString();
  if (leadsEl) leadsEl.textContent = monthlyLeads.toLocaleString();
  if (revEl) revEl.textContent = formattedRev;

  // Recommend optimal tier
  let planId = 'pricing-starter';
  let planName = 'Starter';
  if (accounts <= 2) {
    planId = 'pricing-starter';
    planName = 'Starter Plan';
  } else if (accounts <= 7) {
    planId = 'pricing-growth';
    planName = 'Growth Plan (Recommended)';
  } else if (accounts <= 20) {
    planId = 'pricing-professional';
    planName = 'Professional Plan';
  } else {
    planId = 'pricing-scale';
    planName = 'Scale Agency Cluster';
  }

  if (recPlanEl) recPlanEl.textContent = planName;

  // Pulse glow on recommended card
  document.querySelectorAll('.pricing-card').forEach((c) => c.classList.remove('roi-recommended'));
  const targetCard = document.getElementById(planId);
  if (targetCard) targetCard.classList.add('roi-recommended');
}

const roiSlider = document.getElementById('roi-slider');
if (roiSlider) {
  roiSlider.addEventListener('input', updateRoiCalculator);
  updateRoiCalculator();
}

// =============================================================
// 4. Interactive Voice Note Previewer Simulator
// =============================================================
(function initVoiceSimulator() {
  const playBtn = document.getElementById('voice-sim-play-btn');
  const waveBars = document.querySelectorAll('.voice-wave-bar');
  const timerEl = document.getElementById('voice-sim-timer');
  const transcriptEl = document.getElementById('voice-sim-transcript');

  if (!playBtn) return;

  let isPlaying = false;
  let interval = null;
  let seconds = 0;
  const maxSeconds = 14;

  playBtn.addEventListener('click', () => {
    isPlaying = !isPlaying;

    if (isPlaying) {
      playBtn.innerHTML = '<span>⏸ Pause Sample</span>';
      waveBars.forEach((bar) => bar.classList.add('playing'));
      if (transcriptEl) transcriptEl.classList.add('speaking');

      interval = setInterval(() => {
        seconds++;
        if (timerEl) {
          const s = seconds < 10 ? '0' + seconds : seconds;
          timerEl.textContent = `0:${s} / 0:14`;
        }
        if (seconds >= maxSeconds) {
          stopAudio();
        }
      }, 1000);
    } else {
      stopAudio();
    }
  });

  function stopAudio() {
    isPlaying = false;
    clearInterval(interval);
    seconds = 0;
    playBtn.innerHTML = '<span>▶ Listen Realistic Audio Note</span>';
    waveBars.forEach((bar) => bar.classList.remove('playing'));
    if (transcriptEl) transcriptEl.classList.remove('speaking');
    if (timerEl) timerEl.textContent = '0:00 / 0:14';
  }
})();
