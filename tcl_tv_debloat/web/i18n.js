'use strict';

// Lightweight EN / ES UI localization. Defaults to English and restores exact original text on switch.
(function () {
  // Static labels only: dynamically updated headings (#scan, #plan-title, #execute, #result-heading)
  // are intentionally excluded so status/error states are never overwritten with wrong text.
  const ES = {
    '#setup-heading': 'Conecta tu TV',
    '#choose-heading': '¿Qué quieres hacer?',
    '#refresh-devices': 'Actualizar',
    '#discover-tvs': 'Buscar en la red',
    '#review-recovery': 'Primero se guarda y comprueba la recuperación. Si la comprobación falla, se bloquean los cambios. No cubre los datos de las apps ni los restablecimientos de fábrica.',
    '#undo-help': 'Mantén la TV encendida y conectada. Antes de restaurar, se comprobará su estado.',
    '#quick-privacy': 'Reducir ahora la telemetría de TCL',
    '#quick-details > summary': 'Aplicar los ajustes de telemetría con un clic',
    '#quick-details > p': 'Escanea la TV, aplica los ajustes compatibles y guarda la recuperación. Las apps quedan intactas.',
    '#stale-prompt p': 'Actualiza el inventario antes de preparar otros cambios.',
    '#refresh-stale': 'Actualizar la TV',
    '#download-plan': 'Descargar el plan o registro en JSON',
    '#download-restore': 'Descargar el programa de restauración',
    '#preview': 'Revisar cambios',
    '#edit-selection': 'Volver',
    '#continue-scan': 'Hacer más cambios',
    '#undo-latest': 'Deshacer estos cambios',
    '#restore-preview': 'Revisar la restauración',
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
    '#use-basic .goal-desc': 'Guía manual. Requiere restablecimiento de fábrica; la recuperación no puede deshacerlo.',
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
      // Preserve child elements (<svg>, <small>, etc.) by updating only the matching text node.
      if (node.childElementCount > 0) {
        const textNode = [...node.childNodes].find(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim());
        if (textNode) {
          if (!originals.has(selector + ':text')) originals.set(selector + ':text', textNode.textContent);
          textNode.textContent = mode === 'es' ? esText : originals.get(selector + ':text');
        }
      } else {
        if (!originals.has(selector)) originals.set(selector, node.textContent);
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
    window.dispatchEvent(new Event('tv-language'));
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
