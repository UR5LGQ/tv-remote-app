import glob

# 1. Исправляем AndroidManifest.xml для перехвата "Поделиться" и разрешаем HTTP-трафик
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
    content = content.replace("</activity>", intent_filter + "\n            </activity>", 1)

with open(manifest_path, "w", encoding="utf-8") as f:
    f.write(content)

# 2. Обновляем MainActivity.java:
# - открытие внешних http/https ссылок в системном браузере
# - передача текста из "Поделиться" через JS без сброса origin WebView
files = glob.glob("android/app/src/main/java/**/MainActivity.java", recursive=True)
if files:
    with open(files[0], "w", encoding="utf-8") as f:
        f.write("""package com.tvremote.app;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.BridgeWebViewClient;
import org.json.JSONObject;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        if (bridge != null && bridge.getWebView() != null) {
            bridge.getWebView().setWebViewClient(new BridgeWebViewClient(bridge) {
                @Override
                public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                    String url = request.getUrl().toString();
                    if (url.startsWith("http://") || url.startsWith("https://")) {
                        if (!url.startsWith("http://localhost") && !url.startsWith("https://localhost")) {
                            try {
                                Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
                                intent.addCategory(Intent.CATEGORY_BROWSABLE);
                                startActivity(intent);
                                return true;
                            } catch (Exception e) {
                                e.printStackTrace();
                            }
                        }
                    }
                    return super.shouldOverrideUrlLoading(view, request);
                }
            });
        }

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
