// Paste this into the Google Sheet: Extensions > Apps Script. Save, then reload the sheet.
// It adds a "Website" menu. "Update website now" rebuilds the live site from the sheet (about a minute).

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Website')
    .addItem('Update website now', 'publishSite')
    .addSeparator()
    .addItem('One-time setup', 'setup')
    .addToUi();
}

function setup() {
  var ui = SpreadsheetApp.getUi();
  var r = ui.prompt('One-time setup', 'Paste the Netlify build hook link:', ui.ButtonSet.OK_CANCEL);
  if (r.getSelectedButton() !== ui.Button.OK || !r.getResponseText().trim()) return;
  PropertiesService.getScriptProperties().setProperty('HOOK', r.getResponseText().trim());
  ui.alert('Saved. Now use Website > Update website now whenever you change the sheet.');
}

function publishSite() {
  var hook = PropertiesService.getScriptProperties().getProperty('HOOK');
  if (!hook) { setup(); return; }
  var res = UrlFetchApp.fetch(hook, { method: 'post', muteHttpExceptions: true });
  var ok = res.getResponseCode() < 300;
  SpreadsheetApp.getUi().alert(ok
    ? 'Done! Your website will show the changes in about a minute.'
    : 'Something went wrong (code ' + res.getResponseCode() + '). Run Website > One-time setup and paste the link again.');
}
