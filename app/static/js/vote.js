function votePage(team, event, createPaymentUrl, paymentStatusUrl, csrfToken) {
  return {
    // 🔥 FLATTEN biar cocok dengan HTML
    team: team,
    event: event,
    payment: null,

    // Form
    voter: {
      name: '',
      email: '',
      phone: '',
    },

    qty: 1,

    // UI State
    step: 1,
    isLoading: false,
    error: '',
    phoneError: '',

    // 🔥 Alias untuk HTML
    showQrModal: false,
    showSuccessModal: false,

    pollInterval: null,

    createPaymentUrl,
    paymentStatusUrl,
    csrfToken,

    // =========================
    // INIT
    // =========================
    init() {
      console.log('[OK] Alpine votePage init');

      this.$watch('voter.phone', (value) => {
        if (!value) {
          this.phoneError = 'Nomor WhatsApp wajib diisi.';
        } else if (!/^\d{9,13}$/.test(value)) {
          this.phoneError = 'Format nomor tidak valid';
        } else {
          this.phoneError = '';
        }
      });

      this.$watch('qty', (value) => {
        if (!value || value < 1) {
          this.qty = 1;
        }
      });
    },

    // =========================
    // FORMAT
    // =========================
    formatCurrency(amount) {
      return new Intl.NumberFormat('id-ID', {
        style: 'currency',
        currency: 'IDR',
        minimumFractionDigits: 0,
      }).format(amount || 0);
    },

    get totalPrice() {
      return (this.event?.price_per_vote || 0) * (this.qty || 0);
    },

    // =========================
    // QTY
    // =========================
    incrementQty() {
      this.qty++;
    },

    decrementQty() {
      if (this.qty > 1) this.qty--;
    },

    // =========================
    // STEP
    // =========================
    nextStep() {
      this.error = '';

      if (this.phoneError || !this.voter.phone) {
        this.error = this.phoneError || 'Nomor wajib diisi';
        return;
      }

      this.step = 2;
    },

    // =========================
    // CREATE INVOICE
    // =========================
    async createInvoice() {
      this.error = '';

      if (!this.voter.phone) {
        this.error = 'Nomor wajib diisi';
        return;
      }

      this.isLoading = true;

      const payload = {
        event_id: this.event?.id,
        team_id: this.team?.id,
        qty: this.qty,
        voter_name: this.voter.name,
        voter_email: this.voter.email,
        voter_phone: `+62${this.voter.phone}`,
      };

      try {
        const res = await fetch(this.createPaymentUrl, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRF-Token': this.csrfToken,
          },
          body: JSON.stringify(payload),
        });

        const data = await res.json();

        if (!res.ok) throw new Error(data.message || 'Gagal');

        // 🔥 SIMPAN PAYMENT
        this.payment = data.data;

        // 🔥 BUKA QR MODAL
        this.showQrModal = true;

        // polling status
        this.startPolling();
      } catch (e) {
        this.error = e.message;
      } finally {
        this.isLoading = false;
      }
    },

    // =========================
    // POLLING
    // =========================
    startPolling() {
      this.pollInterval = setInterval(async () => {
        try {
          const res = await fetch(`${this.paymentStatusUrl}/${this.payment.id}`);
          const data = await res.json();

          if (data.data.status === 'SUCCESS') {
            clearInterval(this.pollInterval);

            this.showQrModal = false;
            this.showSuccessModal = true;

            this.payment = data.data;
          }
        } catch (e) {
          console.log('Polling error');
        }
      }, 3000);
    },

    // =========================
    // CLOSE MODAL
    // =========================
    closeModal() {
      this.showQrModal = false;
    },
  };
}