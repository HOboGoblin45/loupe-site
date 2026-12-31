// TikTok and Instagram only return people to a website address, so they land here and
// this hands the one-time code to the app. The code is useless without the secret on
// Loupe's server and the Loupe account that asked for it.

function appLink(search) {
  var from = new URLSearchParams(search);
  var to = new URLSearchParams();
  ['code', 'state', 'error'].forEach(function (name) {
    var value = from.get(name);
    if (value) to.set(name, value);
  });
  var query = to.toString();
  return 'loupe://connect' + (query ? '?' + query : '');
}

if (typeof document !== 'undefined') {
  var link = appLink(window.location.search);
  document.getElementById('open').href = link;
  // Keep the code out of the browser's history.
  window.history.replaceState(null, '', '/connect/');
  if (link === 'loupe://connect') {
    document.querySelector('h1').textContent = 'Connect from the Loupe app';
    document.getElementById('note').textContent = 'Open a look in Loupe and choose TikTok or Instagram to connect your account.';
  } else {
    window.location.replace(link);
  }
}

if (typeof module !== 'undefined') module.exports = { appLink: appLink };
