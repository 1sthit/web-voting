document.addEventListener('alpine:init', () => {
    Alpine.data('votePage', (initialData) => ({
        // Data from server
        team: initialData.team,
        event: initialData.event,
        createPaymentUrl: initialData.createPaymentUrl,
        paymentStatusUrl: initialData.paymentStatusUrl,
        csrfToken: initialData.csrfToken,

        // Component state
        voter: { name: '', email: '' },
        qty: 1,
        isLoading: false,
        error: '',
        
        // Modal & payment state
        payment: null,
        showQrModal: false,
        showSuccessModal: false,
        pollingInterval: null,

        // Computed properties
        get totalPrice() {
            const price = this.event.price_per_vote || 0;
            const quantity = parseInt(this.qty) || 0;
            const calculatedTotal = price * quantity;
            console.log('totalPrice computed:', calculatedTotal, 'from price:', price, 'qty:', quantity);
            return calculatedTotal;
        },

        // Methods
        incrementQty() {
            console.log('incrementQty called. Current qty:', this.qty);
            this.qty = (parseInt(this.qty) || 0) + 1;
            console.log('New qty after increment:', this.qty);
        },

        decrementQty() {
            console.log('decrementQty called. Current qty:', this.qty);
            this.qty = Math.max(1, (parseInt(this.qty) || 1) - 1);
            console.log('New qty after decrement:', this.qty);
        },

        formatCurrency(amount) {
            if (typeof amount !== 'number') {
                amount = 0;
            }
            return new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', minimumFractionDigits: 0 }).format(amount);
        },

        async createInvoice() {
            this.isLoading = true;
            this.error = '';
            try {
                const response = await fetch(this.createPaymentUrl, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRF-Token': this.csrfToken
                    },
                    body: JSON.stringify({
                        event_id: this.event.id,
                        team_id: this.team.id,
                        qty: this.qty,
                        voter_name: this.voter.name,
                        voter_email: this.voter.email,
                    }),
                });
                const result = await response.json();
                if (!result.success) {
                    throw new Error(result.message || 'Gagal membuat invoice.');
                }
                this.payment = result.data;
                this.showQrModal = true;
                this.startPolling();
            } catch (err) {
                this.error = err.message;
            } finally {
                this.isLoading = false;
            }
        },

        startPolling() {
            this.pollingInterval = setInterval(async () => {
                if (!this.payment) return;
                const url = this.paymentStatusUrl.replace('PAYMENT_ID_PLACEHOLDER', this.payment.id);
                const response = await fetch(url);
                const result = await response.json();

                if (result.data.status === 'SUCCESS') {
                    this.stopPolling();
                    this.showQrModal = false;
                    // Pass vote details to success modal
                    this.payment.votes = result.data.votes;
                    this.payment.team_name = this.team.name;
                    this.showSuccessModal = true;
                } else if (['FAILED', 'CANCELED', 'EXPIRED'].includes(result.data.status)) {
                    this.stopPolling();
                    this.closeModal();
                    this.error = `Pembayaran ' + result.data.status.toLowerCase() + '. Silakan coba lagi.`;
                }
            }, 3000);
        },

        stopPolling() {
            if (this.pollingInterval) {
                clearInterval(this.pollingInterval);
                this.pollingInterval = null;
            }
        },

        closeModal() {
            this.showQrModal = false;
            this.stopPolling();
        },

        init() {
            console.log('Alpine.js votePage component initialized with initialData:', initialData);
            // Auto-close polling if user navigates away
            window.addEventListener('beforeunload', () => this.stopPolling());

            // Watch for qty changes to ensure it's a valid number
            this.$watch('qty', (value) => {
                const num = parseInt(value);
                if (isNaN(num) || num < 1) {
                    this.qty = 1;
                } else {
                    this.qty = num;
                }
            });
        }
    }));
});
