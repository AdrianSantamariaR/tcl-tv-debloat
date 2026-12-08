'use strict';

// Lightweight EN / ES UI localization. Defaults to English and restores exact original text on switch.
(function () {
  const ES = {
    '#setup-heading': 'Conecta tu TV',
    '#choose-heading': '¿Qué quieres hacer?',
    '#plan-title': 'Revisa tus cambios',
    '#result-heading': 'Cambios guardados',
    '#scan': 'Escanear TV',
    '#refresh-devices': 'Actualizar',
    '#discover-tvs': 'Buscar en la red',
    '#preview': 'Revisar cambios',
    '#execute': 'Aplicar cambios',
    '#edit-selection': 'Volver',
    '#continue-scan': 'Hacer más cambios',
    '#undo-latest': 'Deshacer estos cambios',
    '#restore-preview': 'Revisar deshacer',
    '#refresh-history': 'Actualizar',
    '#compare-scans': 'Comparar escaneos',
    '#rescan': 'Reescanear TV',
    '#suggest-apps': 'Restablecer sugerencias',
    '#clear-selection': 'Limpiar selección',
    '#download-profile-draft': 'Descargar borrador de perfil',
    '#download-profile-draft-banner': 'Descargar borrador de perfil',
    '#download-report': 'Descargar informe (.md)',
    '#download-recovery-zip': 'Descargar paquete (.zip)',
    '#privacy-heading': 'Ajustes de telemetría TCL',
    '#validation-heading': 'Comprueba tu TV',
    '#open-history span': 'Historial',
    '#new-scan span': 'Empezar de nuevo',
    '.flow-nav li[data-stage="connect"] .nav-text': 'Conectar',
    '.flow-nav li[data-stage="choose"] .nav-text': 'Elegir',
    '.flow-nav li[data-stage="review"] .nav-text': 'Revisar',
    '.flow-nav li[data-stage="result"] .nav-text': 'Resultado',
    '#use-smart strong': 'Mantener mi Smart TV',
    '#use-smart .goal-desc': 'Quita extras. Mantiene streaming, casting y voz.',
    '#use-privacy strong': 'Reducir telemetría TCL',
    '#use-privacy .goal-desc': 'Cambia ajustes de privacidad soportados. Sin tocar apps.',
    '#use-hdmi strong': 'HDMI y TV en directo',
    '#use-hdmi .goal-desc': 'Reduce apps smart opcionales. Mantiene entradas y canales.',
    '#use-basic strong': 'Usar TV sin cuenta de Google',
    '#use-basic .goal-desc': 'Guía manual. Requiere restablecimiento de fábrica.',
    '#advanced-details > summary .sum-text': 'Avanzado',
    '#privacy-guide > summary .sum-text': 'Opciones manuales de privacidad',
    '#history-details > summary .sum-text': 'Recuperación e historial',
    '#permission-radar-card h2': 'Radar de permisos y privacidad',
  };

  const PLACEHOLDERS_ES = {
    '#search': 'Buscar por nombre, paquete o función (pulsa /)',
    '#validation-notes': 'Describe qué probaste o dónde hubo un problema',
  };

  const originals = new Map();
  const originalPlaceholders = new Map();

  function applyLanguage(lang) {
    const mode = lang === 'es' ? 'es' : 'en';
    document.documentElement.lang = mode;
    try { localStorage.setItem('tv-lang', mode); } catch { /* ignore storage errors */ }

    for (const [selector, esText] of Object.entries(ES)) {
      const node = document.querySelector(selector);
      if (!node) continue;
      if (!originals.has(selector)) originals.set(selector, node.textContent);
      // Preserve child <svg> icons inside buttons by updating only the last text node when present.
      const hasSvg = node.querySelector('svg');
      if (hasSvg) {
        const textNode = [...node.childNodes].reverse().find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
        if (textNode) {
          if (!originals.has(selector + ':text')) originals.set(selector + ':text', textNode.textContent);
          textNode.textContent = mode === 'es' ? esText : originals.get(selector + ':text');
        }
      } else {
        node.textContent = mode === 'es' ? esText : originals.get(selector);
      }
    }

    for (const [selector, esPh] of Object.entries(PLACEHOLDERS_ES)) {
      const input = document.querySelector(selector);
      if (!input) continue;
      if (!originalPlaceholders.has(selector)) originalPlaceholders.set(selector, input.placeholder);
      input.placeholder = mode === 'es' ? esPh : originalPlaceholders.get(selector);
    }

    const btn = document.getElementById('lang-toggle');
    if (btn) btn.textContent = mode === 'es' ? 'EN' : 'ES';
  }

  window.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('lang-toggle');
    let saved = 'en';
    try { saved = localStorage.getItem('tv-lang') || 'en'; } catch { /* ignore */ }
    if (saved === 'es') applyLanguage('es');
    else if (btn) btn.textContent = 'ES';
    if (btn) {
      btn.addEventListener('click', () => {
        const next = document.documentElement.lang === 'es' ? 'en' : 'es';
        applyLanguage(next);
      });
    }
  });
})();
