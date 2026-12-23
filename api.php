<?php
// FPP mounts only these explicit routes. No separate HTTP listener or shell calls.
function getEndpointsfppnowplayingdisplay() {
    return array(
        array('method'=>'GET','endpoint'=>'config','callback'=>'npdGetConfig'),
        array('method'=>'POST','endpoint'=>'config','callback'=>'npdSaveConfig'),
        array('method'=>'GET','endpoint'=>'status','callback'=>'npdStatus'),
        array('method'=>'GET','endpoint'=>'models','callback'=>'npdModels'),
        array('method'=>'GET','endpoint'=>'fonts','callback'=>'npdFonts'),
        array('method'=>'POST','endpoint'=>'check','callback'=>'npdCheck')
    );
}
function npdRequest($operation, $body = null) {
    $request = array('op'=>$operation);
    if ($body !== null) {
        $request['config'] = $body;
    }
    $wire = json_encode($request);
    if ($wire === false || strlen($wire) > 32767) {
        return json(array('error'=>'Invalid or oversized request.'));
    }
    $stream = @stream_socket_client('unix:///run/fpp-now-playing-display/control.sock', $errno, $errstr, 2);
    if (!$stream) {
        return json(array('error'=>'Display service is not running. Check the plugin log.'));
    }
    stream_set_timeout($stream, 25);
    $wire .= "\n";
    $written = 0;
    while ($written < strlen($wire)) {
        $n = fwrite($stream, substr($wire, $written));
        if ($n === false || $n === 0) { fclose($stream); return json(array('error'=>'Could not contact display service.')); }
        $written += $n;
    }
    $line = fgets($stream, 2000000);
    fclose($stream);
    $result = $line === false ? null : json_decode($line, true);
    return json(is_array($result) ? $result : array('error'=>'Display service did not respond.'));
}
function npdJsonBody() {
    $raw = file_get_contents('php://input', false, null, 0, 32768);
    return is_string($raw) && strlen($raw) < 32768 ? json_decode($raw, true) : null;
}
function npdGetConfig(){ return npdRequest('config'); }
function npdStatus(){ return npdRequest('status'); }
function npdModels(){ return npdRequest('models'); }
function npdFonts(){ return npdRequest('fonts'); }
function npdSaveConfig(){
    $body = npdJsonBody();
    if (!is_array($body)) return json(array('error'=>'Expected JSON settings.'));
    return npdRequest('save', $body);
}
function npdCheck(){
    $body = npdJsonBody();
    if (!is_array($body)) return json(array('error'=>'Expected JSON settings.'));
    return npdRequest('check', $body);
}
?>
