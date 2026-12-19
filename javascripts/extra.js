window.onload = function() {
    // 置き換えで要素数が変わっても飛ばさないよう、配列にコピーしてから処理する
    // （1ページに YOUTUBE を複数置いても、すべて埋め込みに変換される）
    var tag = Array.prototype.slice.call(document.getElementsByTagName('img'));
    for (var i = 0; i < tag.length; i++) {
        if(tag[i].alt == "YOUTUBE") {
        	var src = tag[i].src;
        	src = src.match(".+/(.+?)$")[1];
        	var out = "";
        	out += "<div class=\"youtube\">";
        	out += "<iframe width=\"853\" height=\"480\" ";
        	out += "src=\"https://www.youtube-nocookie.com/embed/";
        	out += src;
        	out += "\" ";
        	out += "frameborder=\"0\" allow=\"accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture\" allowfullscreen></iframe>";
        	out += "</div>";
        	tag[i].outerHTML = out;
        }
    }
}
// 推論サンプル（Neural Drive）の埋め込み用。
// サンプルの中のダイアログ（モデル解説、層の詳細、特徴量を調べる）は、iframe 全体の中央に表示される。
// iframe は画面より縦に長くなることがあるので、そのままだとダイアログが画面の外にはみ出す。
// そこで、いま画面に見えている範囲（上端と下端）をサンプルに渡して、その中に収まるようにする。
// サンプルのファイル（quick/demo/neural-drive/ の index.html と evolution.html）自体は書き換えない。
document.addEventListener("DOMContentLoaded", function() {
    var frame = document.querySelector('.neural-drive iframe');
    if (!frame) {
        return;
    }
    var last = '';
    // サンプルが読み込まれていれば、その document を返す（読み込み前は about:blank なので null）
    function sampleDocument() {
        try {
            var doc = frame.contentDocument;
            return doc && doc.querySelector('dialog') ? doc : null;
        } catch (e) {
            return null;
        }
    }
    // ページ上部のヘッダーの下端。ここから画面の下端までが、サンプルを見られる範囲
    function headerBottom() {
        var header = document.querySelector('.md-header');
        return header ? Math.max(0, header.getBoundingClientRect().bottom) : 0;
    }
    function fit() {
        var doc = sampleDocument();
        if (!doc) {
            return;
        }
        var rect = frame.getBoundingClientRect();
        var top = 0;
        var bottom = 0;
        if (document.fullscreenElement !== frame) {
            // ヘッダーに隠れている分と、画面の下にはみ出している分
            var edge = headerBottom();
            top = Math.min(Math.max(edge - rect.top, 0), rect.height);
            bottom = Math.min(Math.max(rect.bottom - window.innerHeight, 0), rect.height);
            // 見えている範囲がせまいときも、ダイアログ用に最低限の高さは残す
            var least = Math.max(0, Math.min(rect.height, 360, window.innerHeight - edge));
            if (rect.height - top - bottom < least) {
                top = Math.min(top, rect.height - least);
                bottom = rect.height - top - least;
            }
        }
        var value = Math.round(top) + 'px ' + Math.round(bottom) + 'px';
        if (value === last) {
            return;
        }
        last = value;
        doc.documentElement.style.setProperty('--host-top', Math.round(top) + 'px');
        doc.documentElement.style.setProperty('--host-bottom', Math.round(bottom) + 'px');
    }
    // ダイアログが開いたときに、サンプルが画面の端に少ししか見えていなければ、
    // ページを動かして、ダイアログを出せる範囲を広げる
    function reveal() {
        if (document.fullscreenElement === frame) {
            return;
        }
        var rect = frame.getBoundingClientRect();
        var edge = headerBottom();
        var visible = Math.min(rect.bottom, window.innerHeight) - Math.max(rect.top, edge);
        if (visible >= Math.min(rect.height, window.innerHeight - edge, 480)) {
            return;
        }
        var move = 0;
        if (rect.top > edge) {
            move = Math.min(rect.top - edge, rect.bottom - window.innerHeight);
        } else if (rect.bottom < window.innerHeight) {
            move = -Math.min(window.innerHeight - rect.bottom, edge - rect.top);
        }
        if (move) {
            window.scrollBy({ top: move, behavior: 'smooth' });
        }
    }
    function setup() {
        var doc = sampleDocument();
        if (!doc) {
            return;
        }
        if (!doc.getElementById('host-dialog-fit')) {
            var css = doc.createElement('style');
            css.id = 'host-dialog-fit';
            css.textContent =
                'dialog:modal{top:var(--host-top,0px);bottom:var(--host-bottom,0px);' +
                'max-height:calc((100vh - var(--host-top,0px) - var(--host-bottom,0px))*.88)}';
            doc.head.appendChild(css);
            var observer = new MutationObserver(function(records) {
                for (var i = 0; i < records.length; i++) {
                    if (records[i].target.open) {
                        reveal();
                        return;
                    }
                }
            });
            var dialogs = doc.querySelectorAll('dialog');
            for (var i = 0; i < dialogs.length; i++) {
                observer.observe(dialogs[i], { attributes: true, attributeFilter: ['open'] });
            }
        }
        last = '';
        fit();
    }
    frame.addEventListener('load', setup);
    window.addEventListener('scroll', fit, { passive: true });
    window.addEventListener('resize', fit);
    document.addEventListener('fullscreenchange', fit);
    setup();
});
document.addEventListener("DOMContentLoaded", function() {
    var codeBlocks = document.querySelectorAll('pre > code');
    codeBlocks.forEach(function(codeBlock) {
        var button = document.createElement('button');
        button.className = 'copy-button';
        button.title = 'コードをコピー';
        codeBlock.parentNode.appendChild(button);

        button.addEventListener('click', function() {
            var range = document.createRange();
            range.selectNodeContents(codeBlock);
            window.getSelection().removeAllRanges();
            window.getSelection().addRange(range);
            document.execCommand('copy');
            window.getSelection().removeAllRanges();
            alert('コードをコピーしました');
        });
    });
});
