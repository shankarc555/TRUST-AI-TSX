from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    result = page.evaluate("""
        async () => {
            const audioElement = document.createElement('audio');
            const videoElement = document.createElement('video');
            const context = new AudioContext();

            const result = {
                audioContextAvailable: !!context,
                sampleRate: context.sampleRate,
                mp4Audio: audioElement.canPlayType(
                    'audio/mp4; codecs="mp4a.40.2"'
                ),
                aacAudio: audioElement.canPlayType(
                    'audio/aac'
                ),
                mp4Video: videoElement.canPlayType(
                    'video/mp4; codecs="avc1.42E01E, mp4a.40.2"'
                )
            };

            await context.close();
            return result;
        }
    """)

    print("\n===== BROWSER MEDIA SUPPORT =====")
    print(result)

    browser.close()
