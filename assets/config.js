// Deployment settings. Leave analytics null to record nothing.
// analytics examples:
//   { provider: 'plausible' }  (also add the Plausible script tag to index.html)
//   { provider: 'umami' }      (also add the Umami script tag)
//   { provider: 'endpoint', url: 'https://your-collector.example/events' }
window.ATLAS_CONFIG = {
  repo: 'https://github.com/Jiaqian-Janelle/MARKET',
  waitlistUrl: '',      // e.g. a Tally / Typeform / Google Form link for the Pro waitlist
  analytics: null,
  forecastsUrl: ''     // e.g. 'data/forecasts.json' once the model publishes forecasts
};
