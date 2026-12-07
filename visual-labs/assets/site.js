// Links marked data-vault go to the Vault: show a short notice first, then follow the link.
(function () {
  var t;
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a[data-vault]');
    if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button !== 0) return;
    ev.preventDefault();
    if (!t) { t = document.createElement('div'); t.className = 'vs-toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.innerHTML = '<b>Visual lab not yet available</b>' + (a.dataset.msg || 'Taking you to this subject’s resource page on the Vault…');
    requestAnimationFrame(function () { t.classList.add('on'); });
    setTimeout(function () { location.href = a.href; }, 1700);
  });
})();
