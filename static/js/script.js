document.addEventListener('DOMContentLoaded', () => {
    const contactBtn = document.getElementById('contact-btn'); // Используем id
    const contactModal = document.getElementById('contact-modal');
    const closeBtn = document.querySelector('.modal .close');

    if (contactBtn && contactModal) {
        contactBtn.addEventListener('click', () => {
            contactModal.style.display = 'flex';
        });

        closeBtn.addEventListener('click', () => {
            contactModal.style.display = 'none';
        });

        window.addEventListener('click', (event) => {
            if (event.target === contactModal) {
                contactModal.style.display = 'none';
            }
        });
    }
});
function copyToClipboard(elementId) {
    const text = document.getElementById(elementId).textContent || document.getElementById(elementId).innerText;
    navigator.clipboard.writeText(text).then(() => {
        const message = document.getElementById('copy-message');
        message.style.display = 'block';
        setTimeout(() => {
            message.style.display = 'none';
        }, 1500);
    });
}
