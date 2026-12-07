import glob

# 1. Обновляем AndroidManifest.xml: разрешаем HTTP-трафик и перехват "Поделиться"
manifest_path = "android/app/src/main/AndroidManifest.xml"
with open(manifest_path, "r", encoding="utf-8") as f:
    content = f.read()

if 'android:usesCleartextTraffic="true"' not in content:
    content = content.replace("<application", '<application android:usesCleartextTraffic="true"', 1)

intent_filter = """
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
"""
if "action.SEND" not in content:
    content = content.replace("</activity>", intent_filter + "            </activity>", 1)

with open(manifest_path, "w", encoding="utf-8") as f:
    f.write(content)

# 2. Обновляем MainActivity.java без замены стандартного WebViewClient Capacitor
files = glob.glob("android/app/src/main/java/**/MainActivity.java", recursive=True)
if files:
    with open(files[0], "w", encoding="utf-8") as f:
        f.write("""package com.tvremote.app;

import android.content.Intent;
import android.os.Bundle;
import com.getcapacitor.BridgeActivity;
import org.json.JSONObject;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        handleIntent(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIntent(intent);
    }

    private void handleIntent(Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        String type = intent.getType();
        if (Intent.ACTION_SEND.equals(action) && "text/plain".equals(type)) {
            String sharedText = intent.getStringExtra(Intent.EXTRA_TEXT);
            if (sharedText != null && bridge != null && bridge.getWebView() != null) {
                final String js = "if (typeof applySharedUrl === 'function') { applySharedUrl(" + JSONObject.quote(sharedText) + "); }";
                bridge.getWebView().postDelayed(() -> bridge.getWebView().evaluateJavascript(js, null), 500);
            }
        }
    }
}
""")
