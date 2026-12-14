(() => {
    const body = document.body;
    const toggle = document.querySelector('[data-sidebar-toggle]');
    const close = document.querySelector('[data-sidebar-close]');
    const overlay = document.querySelector('[data-sidebar-overlay]');

    if (!toggle) return;

    const setSidebar = (open) => {
        body.classList.toggle('sidebar-open', open);
        toggle.setAttribute('aria-expanded', String(open));

        if (overlay) {
            overlay.setAttribute('aria-hidden', String(!open));
        }
    };

    toggle.addEventListener('click', () => {
        setSidebar(!body.classList.contains('sidebar-open'));
    });

    close?.addEventListener('click', () => setSidebar(false));
    overlay?.addEventListener('click', () => setSidebar(false));

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') setSidebar(false);
    });

    window.addEventListener('resize', () => {
        if (window.innerWidth > 760) setSidebar(false);
    });
})();
