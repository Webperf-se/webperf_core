/*
 * USED FOR SITESPEED TEST when tests.sitespeed.connectivity.engine is "chrome".
 *
 * Shapes the network inside Chrome with the DevTools protocol, the same way as
 * network throttling in Chrome DevTools. Unlike the throttle engine it needs no
 * kernel module (ifb) and no NET_ADMIN, so it also works in Docker Desktop on Mac.
 *
 * Values come from --browsertime.webperf.networkDown (kbit/s),
 * --browsertime.webperf.networkUp (kbit/s) and --browsertime.webperf.networkRtt (ms).
 */
module.exports = async function (context, commands) {
    const options = context.options.webperf || {};
    const down = Number(options.networkDown);
    const up = Number(options.networkUp);
    const rtt = Number(options.networkRtt);
    if (!(down > 0 && up > 0 && rtt >= 0)) {
        throw new Error('chrome-network.cjs needs networkDown, networkUp and networkRtt');
    }

    const cdpClient = commands.cdp.engineDelegate.getCDPClient();
    await cdpClient.send('Network.enable');
    await cdpClient.send('Network.emulateNetworkConditions', {
        offline: false,
        latency: rtt,
        // kbit/s to bytes/s
        downloadThroughput: down * 1000 / 8,
        uploadThroughput: up * 1000 / 8
    });
    // Python checks for this line, so a result without shaping is never rated.
    context.log.info(`WEBPERF NETWORK SHAPED: ${down}/${up}/${rtt}`);
};
