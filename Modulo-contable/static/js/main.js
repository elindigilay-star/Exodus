document.addEventListener('DOMContentLoaded', function () {
  var toggles = document.querySelectorAll('.nav-toggle');
  toggles.forEach(function (btn) {
    btn.addEventListener('click', function () {
      var expanded = btn.getAttribute('aria-expanded') === 'true';
      btn.setAttribute('aria-expanded', String(!expanded));
      var submenu = document.getElementById(btn.getAttribute('aria-controls'));
      if (submenu) submenu.classList.toggle('open');
    });
  });

  var activeSub = document.querySelector('.submenu a.active');
  if (activeSub) {
    var submenu = activeSub.closest('.submenu');
    var toggle = submenu && submenu.parentElement.querySelector('.nav-toggle');
    if (submenu) submenu.classList.add('open');
    if (toggle) {
      toggle.setAttribute('aria-expanded', 'true');
      toggle.classList.add('active');
    }
  }
});

/* ------------------------------------------------------------------
   Cuadro de confirmación de EXODUS (reemplaza a window.confirm)
   Uso en JS:   if (!(await exodusConfirm('¿Eliminar esto? Detalle opcional.'))) return;
   Uso en form: <form data-confirm="¿Eliminar esto?"> ... </form>
------------------------------------------------------------------- */
(function () {
  var cerrarActivo = null;

  window.exodusConfirm = function (mensaje, opciones) {
    opciones = opciones || {};
    if (cerrarActivo) cerrarActivo(false);

    return new Promise(function (resolve) {
      var texto = String(mensaje || '');
      var corte = texto.indexOf('?');
      var titulo = corte >= 0 ? texto.slice(0, corte + 1) : texto;
      var detalle = corte >= 0 ? texto.slice(corte + 1).trim() : '';
      var previo = document.activeElement;

      var overlay = document.createElement('div');
      overlay.className = 'exo-confirm-overlay';

      var caja = document.createElement('div');
      caja.className = 'exo-confirm';
      caja.setAttribute('role', 'alertdialog');
      caja.setAttribute('aria-modal', 'true');
      caja.setAttribute('aria-labelledby', 'exo-confirm-titulo');

      var h = document.createElement('p');
      h.className = 'exo-confirm-title';
      h.id = 'exo-confirm-titulo';
      h.textContent = titulo;
      caja.appendChild(h);

      if (detalle) {
        var d = document.createElement('p');
        d.className = 'exo-confirm-text';
        d.textContent = detalle;
        caja.appendChild(d);
      }

      var acciones = document.createElement('div');
      acciones.className = 'exo-confirm-actions';

      var btnAceptar = document.createElement('button');
      btnAceptar.type = 'button';
      btnAceptar.className = 'exo-confirm-btn aceptar';
      btnAceptar.textContent = opciones.aceptar || 'Aceptar';

      var soloAceptar = !!opciones.soloAceptar;
      var btnCancelar = document.createElement('button');
      btnCancelar.type = 'button';
      btnCancelar.className = 'exo-confirm-btn cancelar';
      btnCancelar.textContent = opciones.cancelar || 'Cancelar';

      acciones.appendChild(btnAceptar);
      if (!soloAceptar) acciones.appendChild(btnCancelar);
      caja.appendChild(acciones);
      overlay.appendChild(caja);

      function cerrar(resultado) {
        document.removeEventListener('keydown', teclas, true);
        cerrarActivo = null;
        overlay.classList.remove('visible');
        setTimeout(function () { overlay.remove(); }, 180);
        if (previo && previo.focus) previo.focus();
        resolve(resultado);
      }

      function teclas(e) {
        if (e.key === 'Escape') {
          e.preventDefault();
          cerrar(false);
        } else if (e.key === 'Tab') {
          if (soloAceptar) {
            e.preventDefault();
            btnAceptar.focus();
          } else {
            e.preventDefault();
            (document.activeElement === btnAceptar ? btnCancelar : btnAceptar).focus();
          }
        }
      }

      btnAceptar.addEventListener('click', function () { cerrar(true); });
      btnCancelar.addEventListener('click', function () { cerrar(false); });
      overlay.addEventListener('mousedown', function (e) {
        if (e.target === overlay) cerrar(false);
      });

      cerrarActivo = cerrar;
      document.addEventListener('keydown', teclas, true);
      document.body.appendChild(overlay);
      requestAnimationFrame(function () { overlay.classList.add('visible'); });
      btnAceptar.focus();
    });
  };

  // Formularios con data-confirm: se envían solo si la persona acepta
  document.addEventListener('submit', function (e) {
    var form = e.target;
    var mensaje = form.getAttribute && form.getAttribute('data-confirm');
    if (!mensaje || form.dataset.confirmado === '1') return;

    e.preventDefault();
    var emisor = e.submitter;
    window.exodusConfirm(mensaje).then(function (ok) {
      if (!ok) return;
      form.dataset.confirmado = '1';
      if (form.requestSubmit) {
        form.requestSubmit(emisor || undefined);
      } else {
        form.submit();
      }
      delete form.dataset.confirmado;
    });
  }, true);

  // Aviso tipo EXODUS (reemplaza alert del navegador)
  window.exodusAlert = function (mensaje, opciones) {
    opciones = opciones || {};
    var texto = String(mensaje || 'Ocurrió un error.');
    return window.exodusConfirm(texto, {
      aceptar: opciones.aceptar || 'Aceptar',
      soloAceptar: true
    }).then(function () { return undefined; });
  };

  // Captura errores no controlados para evitar alertas nativas fuera de lugar.
  window.addEventListener('error', function (e) {
    if (e && e.message) {
      console.error('Error JS:', e.message, e.error || '');
    }
  });
})();

/* ------------------------------------------------------------------
   Validación/restricción de campos por tipo de dato.
   Se activa con data-tipo en inputs/textarea:
     letras    -> letras, espacios, acentos, ñ
     numeros   -> solo dígitos
     decimal   -> dígitos y separador decimal (. o ,)
     documento -> dígitos y guion (NIT/documentos)
     telefono  -> dígitos, espacios, +, -
     alfanum   -> letras, números, espacios y acentos
     usuario   -> letras, números, punto, guion y guion bajo
------------------------------------------------------------------- */
(function () {
  function filtrar(valor, tipo) {
    switch (tipo) {
      case 'letras':
        return valor.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]/g, '');
      case 'numeros':
        return valor.replace(/[^0-9]/g, '');
      case 'decimal': {
        var limpio = valor.replace(/[^0-9.,]/g, '');
        var partes = limpio.split(/[.,]/);
        if (partes.length <= 1) return limpio;
        return partes[0] + '.' + partes.slice(1).join('');
      }
      case 'documento':
        return valor.replace(/[^0-9\-]/g, '');
      case 'telefono':
        return valor.replace(/[^0-9+\-\s]/g, '');
      case 'alfanum':
        return valor.replace(/[^A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\s]/g, '');
      case 'usuario':
        return valor.replace(/[^A-Za-z0-9._\-]/g, '');
      case 'codigo':
        return valor.replace(/[^A-Za-z0-9._\-\/]/g, '');
      default:
        return valor;
    }
  }

  function aplicar(input) {
    var tipo = input.dataset.tipo;
    if (!tipo) return;
    var nuevo = filtrar(input.value, tipo);
    if (nuevo !== input.value) {
      var pos = input.selectionStart;
      var delta = input.value.length - nuevo.length;
      input.value = nuevo;
      if (pos !== null) {
        var nuevaPos = Math.max(0, pos - delta);
        input.setSelectionRange(nuevaPos, nuevaPos);
      }
    }
  }

  document.addEventListener('input', function (e) {
    var el = e.target;
    if (el && el.dataset && el.dataset.tipo) aplicar(el);
  }, true);

  document.addEventListener('paste', function (e) {
    var el = e.target;
    if (!el || !el.dataset || !el.dataset.tipo) return;
    e.preventDefault();
    var texto = (e.clipboardData || window.clipboardData).getData('text') || '';
    var limpio = filtrar(texto, el.dataset.tipo);
    var inicio = el.selectionStart || 0;
    var fin = el.selectionEnd || 0;
    el.value = el.value.slice(0, inicio) + limpio + el.value.slice(fin);
    var pos = inicio + limpio.length;
    el.setSelectionRange(pos, pos);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  }, true);

  // Aviso tipo EXODUS (reemplaza alert del navegador)
  window.exodusAlert = function (mensaje, opciones) {
    opciones = opciones || {};
    var texto = String(mensaje || 'Ocurrió un error.');
    return window.exodusConfirm(texto, {
      aceptar: opciones.aceptar || 'Aceptar',
      cancelar: opciones.cancelar || 'Cerrar'
    }).then(function () { return undefined; });
  };

  // Captura errores no controlados para evitar alertas nativas fuera de lugar.
  window.addEventListener('error', function (e) {
    if (e && e.message) {
      console.error('Error JS:', e.message, e.error || '');
    }
  });
})();
