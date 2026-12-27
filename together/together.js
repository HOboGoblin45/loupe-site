/* Loupe: the web half of Ask (/ask/?c=CODE) and Taste Match (/match/?c=CODE).
   A friend can vote or play here without the app or an account.

   Rules live on the server (loupe-app/supabase/2026-12_together.sql): who has
   voted, what may be shown, when it closes. This page draws what it is given.
   It is never told who made the link, so it cannot leak that.

   Everything from the server is set as text, never as HTML. */
(function () {
  'use strict';

  var API = 'https://aruguxhcexfvyyfboklt.supabase.co/rest/v1/rpc/';
  var KEY = 'sb_publishable_MfK9YAdnRuJ0B3FmvBkQhA_uBguMBHJ'; // publishable, same as /u/
  var APPSTORE = 'https://apps.apple.com/app/id6781137336';
  var STORE_KEY = 'loupe.together.key';

  // Keys match the CHECK constraint in the migration; labels match src/lib/together.ts.
  var REASONS = [
    ['so_you', 'So you', true],
    ['versatile', 'Goes with everything', true],
    ['good_price', 'Good price', true],
    ['have_similar', 'You own one like it', false],
    ['too_pricey', 'Too pricey', false],
    ['not_you', 'Not you', false]
  ];

  /* ── pure helpers (tools/test_together_pages.js runs these) ── */

  function readCode(search) {
    var m = /[?&]c=([a-z0-9]{12})(?:&|$)/.exec(search || '');
    return m ? m[1] : null;
  }
  function percent(n, total) { return total > 0 ? Math.round((n / total) * 100) : 0; }
  function votedFor(choice, pieces) { return pieces === 1 ? choice === 1 : choice >= 0; }
  function likedAt(mask, i) { return ((mask >> i) & 1) === 1; }
  function maskFrom(likes) {
    return likes.reduce(function (m, liked, i) { return liked ? m | (1 << i) : m; }, 0);
  }
  function matchTitle(same, total) {
    var r = total > 0 ? same / total : 0;
    if (r >= 0.85) return 'Style twins';
    if (r >= 0.65) return 'Same wavelength';
    if (r >= 0.45) return 'Good influences';
    return 'Opposites attract';
  }
  function verdict(counts, total, items) {
    if (!total) return 'No votes yet';
    if (items.length === 1) {
      var yes = counts['1'] || 0;
      if (yes * 2 === total) return 'Split down the middle';
      return yes * 2 > total ? yes + ' of ' + total + ' say get it' : (total - yes) + ' of ' + total + ' say skip it';
    }
    var top = 0, leaders = [];
    Object.keys(counts).forEach(function (k) {
      if (counts[k] > top) { top = counts[k]; leaders = [k]; } else if (counts[k] === top) leaders.push(k);
    });
    if (leaders.length !== 1) return 'It is a tie';
    if (leaders[0] === '-1') return 'Friends say none of these';
    var p = items[Number(leaders[0])] || {};
    return (p.brand || p.name || 'One piece') + ' is winning';
  }
  function failure(message) {
    if (/closed/.test(message)) return 'Voting has closed on this one.';
    if (/not_found/.test(message)) return 'This link is no longer available.';
    if (/full/.test(message)) return 'This one has had all the answers it can take.';
    return 'That didn’t save. Please check your connection and try again.';
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      REASONS: REASONS, readCode: readCode, percent: percent, votedFor: votedFor, likedAt: likedAt,
      maskFrom: maskFrom, matchTitle: matchTitle, verdict: verdict, failure: failure
    };
    return;
  }

  /* ── plumbing ── */

  var main = document.getElementById('main');
  var code = readCode(location.search);
  var memoryKey = null;

  /* A random id for this browser, so one person votes once. It says nothing about them. */
  function guestKey() {
    if (memoryKey) return memoryKey;
    try { memoryKey = localStorage.getItem(STORE_KEY); } catch (e) { /* storage is blocked */ }
    if (!/^[A-Za-z0-9-]{16,64}$/.test(memoryKey || '')) {
      var bytes = crypto.getRandomValues(new Uint8Array(16));
      memoryKey = Array.prototype.map.call(bytes, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      try { localStorage.setItem(STORE_KEY, memoryKey); } catch (e) { /* kept for this visit only */ }
    }
    return memoryKey;
  }

  function call(fn, args) {
    return fetch(API + fn, {
      method: 'POST',
      headers: { apikey: KEY, Authorization: 'Bearer ' + KEY, 'Content-Type': 'application/json' },
      body: JSON.stringify(args)
    }).then(function (r) {
      return r.json().catch(function () { return null; }).then(function (body) {
        if (!r.ok) throw new Error((body && body.message) || 'offline');
        return body;
      });
    });
  }

  function el(tag, props, children) {
    var n = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      if (k === 'text') n.textContent = props[k];
      else if (k === 'onclick') n.addEventListener('click', props[k]);
      else if (props[k] !== null && props[k] !== undefined && props[k] !== false) n.setAttribute(k, props[k] === true ? '' : props[k]);
    });
    (children || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function show(children) {
    main.replaceChildren(el('div', { class: 'wrap' }, children));
  }
  function button(label, cls, onclick) {
    return el('button', { type: 'button', class: 'btn ' + cls, text: label, onclick: onclick });
  }
  function https(u) { return typeof u === 'string' && /^https:\/\//i.test(u) ? u : ''; }
  function price(n) { return typeof n === 'number' && n > 0 ? '$' + Math.round(n).toLocaleString('en-US') : ''; }

  function photo(p) {
    var src = https(p.image);
    return src ? el('img', { src: src, alt: (p.brand ? p.brand + ', ' : '') + (p.name || ''), draggable: 'false' }) : null;
  }
  function words(p) {
    return el('div', { class: 'text' }, [
      p.brand ? el('div', { class: 'brand', text: p.brand }) : null,
      el('div', { class: 'name', text: p.name || '' }),
      price(p.price) ? el('div', { class: 'price', text: price(p.price) }) : null
    ]);
  }
  /* The photo and words link to the piece's page on this site. */
  function piece(p, extra) {
    var href = p.productId ? '/product/' + encodeURIComponent(p.productId) + '/' : null;
    return el('div', { class: 'piece' }, [
      el(href ? 'a' : 'div', { class: 'card', href: href }, [el('span', { class: 'photo' }, [photo(p)]), words(p)])
    ].concat(extra || []));
  }
  function grid(items, extra) {
    return el('div', { class: 'pieces' + (items.length === 1 ? ' one' : '') }, items.map(function (p, i) {
      return piece(p, extra ? extra(i) : null);
    }));
  }
  function invite(title, body) {
    return el('section', { class: 'invite' }, [
      el('h2', { class: 'serif', text: title }),
      el('p', { text: body }),
      el('a', { class: 'btn', href: APPSTORE, text: 'Get Loupe on the App Store' })
    ]);
  }
  function state(title, body, action) {
    show([el('div', { class: 'state' }, [
      el('h1', { class: 'serif', text: title }), el('p', { text: body }), action
    ])]);
  }
  function gone() {
    state('This link has ended', 'It may have been deleted, or cut short by the app it was sent in. Ask your friend to send it again.',
      el('a', { class: 'btn', href: APPSTORE, text: 'Get Loupe on the App Store' }));
  }
  function load(fn, args, render) {
    if (!code) { gone(); return; }
    state('Opening…', '', null);
    call(fn, args).then(function (data) {
      if (!data || !Array.isArray(data.items) || !data.items.length) gone(); else render(data);
    }, function () {
      state('Couldn’t open it', 'Please check your connection.', button('Try again', '', function () { load(fn, args, render); }));
    });
  }

  /* ── Ask ── */

  function startAsk() {
    var reason = null, busy = false, problem = '';

    function vote(choice, why) {
      if (busy) return;
      busy = true;
      call('cast_ask_vote', { p_code: code, p_choice: choice, p_reason: why, p_voter: guestKey() }).then(function (next) {
        reason = why; problem = ''; busy = false;
        if (next) { var first = !shown; draw(next); if (first) window.scrollTo(0, 0); }
      }, function (e) {
        busy = false; problem = failure(e.message);
        draw(last);
      });
    }

    var last = null, shown = false;

    function bar(label, n, total) {
      var pct = percent(n, total);
      var fill = el('div', { class: 'fill' });
      fill.style.width = pct + '%';
      return el('div', { class: 'bar' }, [
        el('div', { class: 'head' }, [el('span', { text: label }), el('span', { text: pct + '%' })]),
        el('div', { class: 'track', 'aria-hidden': 'true' }, [fill])
      ]);
    }

    function draw(ask) {
      last = ask;
      var items = ask.items, n = items.length, counts = ask.counts || null, total = ask.total || 0;
      var mine = typeof ask.myChoice === 'number' ? ask.myChoice : null;
      var canVote = ask.open && mine === null;
      shown = counts !== null;
      document.title = ask.question + ' · Loupe';

      show([
        el('p', { class: 'eyebrow', text: 'A friend is asking' }),
        el('h1', { class: 'serif', text: ask.question }),
        counts ? el('p', { class: 'lead', role: 'status', text: verdict(counts, total, items) }) : null,
        !counts && ask.open ? el('p', { class: 'lead', text: 'Vote to see what everyone else said.' }) : null,
        grid(items, n > 1 ? function (i) {
          if (counts) return [bar(mine === i ? 'Your pick' : '', counts[String(i)] || 0, total)];
          return canVote ? [button('This one', 'light small', function () { vote(i, null); })] : [];
        } : null),
        n === 1 && counts ? el('div', {}, [
          bar(mine === 1 ? 'Get it, your vote' : 'Get it', counts['1'] || 0, total),
          bar(mine === 0 ? 'Skip it, your vote' : 'Skip it', counts['0'] || 0, total)
        ]) : null,
        n > 1 && counts && counts['-1'] ? bar(mine === -1 ? 'None of these, your vote' : 'None of these', counts['-1'], total) : null,
        n === 1 && canVote ? el('div', { class: 'pair' }, [
          button('Skip it', 'light', function () { vote(0, null); }),
          button('Get it', '', function () { vote(1, null); })
        ]) : null,
        n > 1 && canVote ? button('None of these', 'light wide', function () { vote(-1, null); }) : null,
        problem ? el('p', { class: 'error', role: 'alert', text: problem }) : null,
        canVote ? el('p', { class: 'note', text: 'Your vote is anonymous here.' }) : null,
        ask.open && mine !== null ? el('section', {}, [
          el('h2', { class: 'serif', text: 'Tell them why' }),
          el('div', { class: 'chips' }, REASONS.filter(function (r) { return r[2] === votedFor(mine, n); }).map(function (r) {
            return el('button', {
              type: 'button', class: 'chip', text: r[1], 'aria-pressed': String(reason === r[0]),
              onclick: function () { vote(mine, reason === r[0] ? null : r[0]); }
            });
          }))
        ]) : null,
        !ask.open ? el('p', { class: 'note', text: 'Voting has closed.' }) : null,
        shown ? invite('Can’t decide on something?', 'Save pieces from independent labels on Loupe and put it to your own friends.') : null
      ]);
    }

    load('get_ask', { p_code: code, p_voter: guestKey() }, draw);
  }

  /* ── Taste Match ── */

  function startMatch() {
    var round, likes;

    function intro() {
      document.title = 'Do we have the same taste? · Loupe';
      show([
        el('p', { class: 'eyebrow', text: 'Taste Match' }),
        el('h1', { class: 'serif', text: 'Do we have the same taste?' }),
        el('p', { class: 'lead', text: 'Your friend swiped ' + round.items.length + ' pieces. Swipe the same ones to see where you agree. It takes about a minute.' }),
        grid(round.items.slice(0, 2)),
        button('Start swiping', 'wide', deal)
      ]);
      window.scrollTo(0, 0);
    }

    function deal() { likes = []; card(); window.scrollTo(0, 0); }

    function card() {
      var i = likes.length, total = round.items.length;
      if (i === total) { finish(''); return; }
      var next = round.items[i + 1];
      var yes = el('span', { class: 'stamp yes', text: 'Love', 'aria-hidden': 'true' });
      var no = el('span', { class: 'stamp no', text: 'Pass', 'aria-hidden': 'true' });
      var top = el('div', { class: 'swipe' }, [el('span', { class: 'photo' }, [photo(round.items[i])]), words(round.items[i]), yes, no]);
      var answered = false;

      function answer(liked) {
        if (answered) return;
        answered = true;
        lean(liked ? 1 : -1, true);
        setTimeout(function () { likes.push(liked); card(); }, 180);
      }
      function lean(dir, away) {
        top.classList.add('settle');
        top.style.transform = away ? 'translateX(' + dir * 130 + '%) rotate(' + dir * 14 + 'deg)' : '';
      }

      var from = null;
      top.addEventListener('pointerdown', function (e) {
        if (answered) return;
        from = e.clientX; top.classList.remove('settle');
        try { top.setPointerCapture(e.pointerId); } catch (err) { /* the pointer already left */ }
      });
      top.addEventListener('pointermove', function (e) {
        if (from === null || answered) return;
        var dx = e.clientX - from;
        top.style.transform = 'translateX(' + dx + 'px) rotate(' + dx / 22 + 'deg)';
        yes.style.opacity = Math.max(0, Math.min(1, dx / 90));
        no.style.opacity = Math.max(0, Math.min(1, -dx / 90));
      });
      function release(e) {
        if (from === null || answered) return;
        var dx = e.type === 'pointercancel' ? 0 : e.clientX - from;
        from = null;
        if (Math.abs(dx) > 90) answer(dx > 0);
        else { yes.style.opacity = no.style.opacity = 0; lean(0, false); }
      }
      top.addEventListener('pointerup', release);
      top.addEventListener('pointercancel', release);

      var undo = el('button', { type: 'button', class: 'undo', text: 'Go back one', disabled: i === 0, onclick: function () {
        if (!answered) { likes.pop(); card(); }
      } });
      var love = button('Love', '', function () { answer(true); });
      var pass = button('Pass', 'light', function () { answer(false); });
      var focus = document.activeElement && document.activeElement.textContent;

      show([
        el('p', { class: 'count', role: 'status', text: (i + 1) + ' of ' + total }),
        el('div', { class: 'progress', 'aria-hidden': 'true' }, round.items.map(function (_, k) { return el('i', { class: k < i ? 'done' : '' }); })),
        el('div', { class: 'deck' }, [
          next ? el('div', { class: 'swipe back', 'aria-hidden': 'true' }, [el('span', { class: 'photo' }, [photo(next)]), words(next)]) : null,
          top
        ]),
        el('div', { class: 'deckbtns' }, [pass, love]),
        undo
      ]);
      // Keep a keyboard user on the button they were using.
      if (focus === 'Love') love.focus(); else if (focus === 'Pass') pass.focus();
    }

    function finish(problem) {
      var input = el('input', { id: 'name', maxlength: '20', autocomplete: 'given-name', enterkeyhint: 'done' });
      var go = button('See how we match', 'wide', function () {
        go.disabled = true;
        call('play_taste_round', { p_code: code, p_picks: maskFrom(likes), p_name: input.value.trim() || null, p_player: guestKey() })
          .then(function (r) { if (r) { result(r); window.scrollTo(0, 0); } else gone(); },
            function (e) { var typed = input.value; finish(failure(e.message)).value = typed; });
      });
      show([
        el('p', { class: 'eyebrow', text: 'All done' }),
        el('h1', { class: 'serif', text: 'Who’s this from?' }),
        el('p', { class: 'lead', text: 'Add your first name so your friend knows it was you, or leave it empty.' }),
        el('label', { for: 'name', text: 'First name (optional)' }),
        input,
        problem ? el('p', { class: 'error', role: 'alert', text: problem }) : null,
        go
      ]);
      return input;
    }

    function result(r) {
      var total = r.items.length;
      if (typeof r.same !== 'number') { gone(); return; }
      var pick = function (a, b) {
        return r.items.filter(function (_, i) { return likedAt(r.myPicks, i) === a && likedAt(r.ownerPicks, i) === b; });
      };
      var both = pick(true, true), theirs = pick(false, true);
      document.title = matchTitle(r.same, total) + ' · Loupe';
      show([
        el('section', { class: 'score' }, [
          el('div', { class: 'big serif' }, [el('span', { text: String(r.same) }), el('small', { text: ' of ' + total })]),
          el('h1', { class: 'serif', text: matchTitle(r.same, total) }),
          el('p', { text: 'That’s how many you called the same way.' })
        ]),
        both.length ? el('h2', { class: 'serif', text: 'You both love' }) : null,
        both.length ? grid(both) : null,
        theirs.length ? el('h2', { class: 'serif', text: 'Only your friend loves' }) : null,
        theirs.length ? grid(theirs) : null,
        invite('Now test someone else', 'Swipe independent labels on Loupe, save what you love, and send a round to your own friends.')
      ]);
    }

    load('get_taste_round', { p_code: code, p_player: guestKey() }, function (r) {
      round = r;
      if (typeof r.same === 'number') result(r); else intro();
    });
  }

  if (document.body.getAttribute('data-page') === 'match') startMatch(); else startAsk();
})();
