/*
 * MailTemplate admin: "Test template" and "Browse vars".
 *
 * The buttons are rendered by dbmail/admin/change_form.html, only for users
 * who may use them. This script needs no jQuery to load, so it works
 * wherever the admin puts it among its scripts. "Browse vars" opens the
 * variables list in a jQuery UI dialog when one is available (Grappelli,
 * django-admin-jqueryui), otherwise in a native <dialog>, otherwise in a
 * popup window.
 */
(function () {
    'use strict';

    function linkUrl(selector, fallback) {
        var link = document.querySelector(selector);
        return link ? link.href : new URL(fallback, document.location.href).href;
    }

    function jQueryWithDialog() {
        var candidates = [
            typeof grp !== 'undefined' ? grp.jQuery : null,
            typeof django !== 'undefined' ? django.jQuery : null
        ];
        for (var i = 0; i < candidates.length; i++) {
            var $ = candidates[i];
            if ($ && $.fn && $.fn.dialog) {
                return $;
            }
        }
        return null;
    }

    function frame(url) {
        var iframe = document.createElement('iframe');
        iframe.src = url;
        iframe.title = 'Browse vars';
        iframe.style.cssText = 'display:block;width:100%;height:100%;border:0;';
        return iframe;
    }

    function showNativeDialog(url) {
        var dialog = document.createElement('dialog');
        dialog.className = 'dbmail-browse-vars-dialog';
        dialog.style.cssText = (
            'width:360px;max-width:90vw;height:500px;max-height:90vh;' +
            'padding:0;display:flex;flex-direction:column;'
        );

        var close = document.createElement('button');
        close.type = 'button';
        close.textContent = '×';
        close.setAttribute('aria-label', 'Close');
        close.style.cssText = (
            'align-self:flex-end;margin:4px;border:0;background:none;' +
            'font-size:20px;line-height:1;cursor:pointer;'
        );
        close.addEventListener('click', function () {
            dialog.close();
        });

        var body = document.createElement('div');
        body.style.cssText = 'flex:1;min-height:0;';
        body.appendChild(frame(url));

        dialog.appendChild(close);
        dialog.appendChild(body);
        // A click on the backdrop lands on the <dialog> element itself.
        dialog.addEventListener('click', function (event) {
            if (event.target === dialog) {
                dialog.close();
            }
        });
        dialog.addEventListener('close', function () {
            dialog.parentNode.removeChild(dialog);
        });
        document.body.appendChild(dialog);
        dialog.showModal();
    }

    window.test_app_template = function () {
        window.location.href = linkUrl('a.dbmail-test-template', '../sendmail/');
    };

    window.show_apps_dialog = function (url) {
        url = url || linkUrl('a.dbmail-browse-vars', '../sendmail/apps/');

        var $ = jQueryWithDialog();
        if ($) {
            $('<div></div>').append(frame(url)).dialog({
                modal: true,
                draggable: true,
                resizable: true,
                height: 500,
                width: 350,
                close: function () {
                    $(this).dialog('destroy').remove();
                }
            });
        } else if (typeof HTMLDialogElement === 'function') {
            showNativeDialog(url);
        } else {
            window.open(url, 'dbmail_browse_vars',
                'width=400,height=550,resizable=yes,scrollbars=yes');
        }
    };

    document.addEventListener('click', function (event) {
        var link = event.target.closest && event.target.closest('a.dbmail-browse-vars');
        if (link) {
            event.preventDefault();
            window.show_apps_dialog(link.href);
        }
    });
})();
