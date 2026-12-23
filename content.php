<div id="npd" class="container-fluid">
  <div class="npd-status card mb-3">
    <div class="card-body">
      <div class="d-flex flex-wrap align-items-center justify-content-between gap-2">
        <h2 class="h5 mb-0">ShowMarquee status</h2>
        <span id="npdState" class="badge bg-secondary">Connecting</span>
      </div>
      <div class="npd-screen my-3"><img id="npdPreview" alt="Latest rendered pixel frame" hidden><span id="npdBlank">No active frame</span></div>
      <div id="npdStatusText" class="small" role="status" aria-live="polite">Loading service status…</div>
      <div id="npdSong" class="fw-semibold"></div>
    </div>
  </div>
  <div role="alert" id="npdNotice" class="alert d-none"></div>
  <form id="npdForm">
    <div class="card mb-3"><div class="card-body">
      <h2 class="h5">Connection</h2>
      <div class="form-check form-switch mb-2">
        <input type="checkbox" class="form-check-input" id="npdEnabled">
        <label class="form-check-label" for="npdEnabled">Enable output</label>
      </div>
      <p class="small">Use a dedicated overlay model. Disable any other plugin or script targeting it.</p>
      <div class="row g-3">
        <div class="col-md-4">
          <label class="form-label" for="npdSource">Playback source</label>
          <select class="form-select" id="npdSource"><option value="remote">Remote FPP</option><option value="local">Local FPP</option></select>
        </div>
        <div class="col-md-8" id="npdRemoteWrap">
          <label class="form-label" for="npdMain">Main FPP address</label>
          <input class="form-control" id="npdMain" placeholder="http://192.0.2.10">
        </div>
        <div class="col-md-8">
          <label class="form-label" for="npdModel">Pixel overlay model</label>
          <div class="input-group"><select class="form-select" id="npdModel"></select><button type="button" class="btn btn-outline-secondary" id="npdReloadModels">Refresh</button></div>
        </div>
        <div class="col-md-4">
          <label class="form-label" for="npdPoll">Poll interval (seconds)</label>
          <input type="number" min="0.5" max="60" step="0.5" class="form-control" id="npdPoll">
        </div>
      </div>
      <button type="button" id="npdCheck" class="btn btn-outline-secondary mt-3">Test connection</button>
    </div></div>
    <div class="card mb-3"><div class="card-body">
      <h2 class="h5">Text appearance</h2>
      <div class="row g-3">
        <div class="col-md-6"><label class="form-label" for="npdFont">Font</label><select id="npdFont" class="form-select"></select></div>
        <div class="col-md-6"><label class="form-label" for="npdLayout">Layout</label><select id="npdLayout" class="form-select"><option value="two">Song title and artist — two lines</option><option value="title">Title only</option><option value="single">Single line</option></select></div>
        <div class="col-md-3"><label class="form-label" for="npdColor">Title color</label><input type="color" class="form-control form-control-color" id="npdColor"></div>
        <div class="col-md-3"><label class="form-label" for="npdArtistColor">Artist color</label><input type="color" class="form-control form-control-color" id="npdArtistColor"></div>
        <div class="col-md-6"><div class="form-check mt-3"><input type="checkbox" class="form-check-input" id="npdSameColor"><label class="form-check-label" for="npdSameColor">Use title color for artist</label></div></div>
        <div class="col-md-6"><div class="form-check"><input type="checkbox" class="form-check-input" id="npdAutoSize"><label class="form-check-label" for="npdAutoSize">Automatically size text</label></div><div class="form-check"><input type="checkbox" class="form-check-input" id="npdCondensed"><label class="form-check-label" for="npdCondensed">Allow condensed font for long titles</label></div></div>
        <div class="col-md-3"><label class="form-label" for="npdTitleSize">Title max size</label><input type="number" min="4" max="128" class="form-control" id="npdTitleSize"></div>
        <div class="col-md-3"><label class="form-label" for="npdArtistSize">Artist max size</label><input type="number" min="4" max="128" class="form-control" id="npdArtistSize"></div>
      </div>
    </div></div>
    <div class="card mb-3"><div class="card-body">
      <h2 class="h5">Song information</h2>
      <div class="row g-3">
        <div class="col-md-6"><label class="form-label" for="npdMetadata">Information source</label><select class="form-select" id="npdMetadata"><option value="filename">Media filename</option><option value="tags">Media metadata (fallback to filename)</option></select></div>
        <div class="col-md-6"><label class="form-label" for="npdOrder">Filename convention</label><select class="form-select" id="npdOrder"><option value="title_artist">Title - Artist</option><option value="artist_title">Artist - Title</option></select></div>
        <div class="col-12"><div class="form-check"><input type="checkbox" class="form-check-input" id="npdAnimations"><label class="form-check-label" for="npdAnimations">Show sequences without music</label></div></div>
      </div>
    </div></div>
    <div class="card mb-3"><div class="card-body">
      <h2 class="h5">Progress bar</h2>
      <div class="form-check mb-2"><input type="checkbox" class="form-check-input" id="npdProgress"><label class="form-check-label" for="npdProgress">Show playback progress</label></div>
      <div class="row g-3">
        <div class="col-md-3"><label class="form-label" for="npdBarHeight">Height (pixels)</label><input type="number" min="1" max="16" id="npdBarHeight" class="form-control"></div>
        <div class="col-md-3"><label class="form-label" for="npdMargin">Side margin (pixels)</label><input type="number" min="0" max="64" id="npdMargin" class="form-control"></div>
        <div class="col-md-3"><label class="form-label" for="npdBarColor">Played color</label><input type="color" class="form-control form-control-color" id="npdBarColor"></div>
        <div class="col-md-3"><label class="form-label" for="npdTrackColor">Remaining color</label><input type="color" class="form-control form-control-color" id="npdTrackColor"></div>
      </div>
    </div></div>
    <div class="card mb-3"><div class="card-body">
      <h2 class="h5">Idle message</h2>
      <label class="form-label" for="npdIdle">Text shown when nothing is playing</label>
      <textarea id="npdIdle" class="form-control" rows="2" maxlength="500"></textarea>
      <div class="form-text">Leave blank to turn the display off when idle. A newline creates two lines.</div>
    </div></div>
    <button id="npdSave" class="btn btn-primary" type="submit" disabled>Save settings</button>
    <span id="npdSaveState" class="ms-2 small" role="status"></span>
  </form>
</div>
