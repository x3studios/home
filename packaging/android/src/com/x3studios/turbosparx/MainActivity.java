package com.x3studios.turbosparx;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.DialogInterface;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.Window;
import android.webkit.CookieManager;
import android.webkit.JavascriptInterface;
import android.webkit.JsPromptResult;
import android.webkit.JsResult;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.TextView;

/**
 * Standalone TurboSparx app for Android phones and tablets.
 *
 * The complete TurboSparx UI is bundled inside the APK under assets/www and
 * runs locally in a full-screen WebView with on-device localStorage state.
 * No PC is required. Pairing with TurboSparx on a home PC over home Wi-Fi is
 * optional. Links to external http/https pages open in the system browser.
 */
public class MainActivity extends Activity {
    private static final String APP_URL = "file:///android_asset/www/index.html";
    private static final String ASSET_BASE_URL = "file:///android_asset/www/";
    private static final String JS_INTERFACE_NAME = "TurboSparxMobile";
    private static final int BACKGROUND = Color.rgb(7, 7, 8);
    private WebView webView;
    private TextView errorView;
    private MobileBridge mobileBridge;
    private WebView study;
    private android.widget.LinearLayout sessionPanel;
    private TextView sessionStatus;

    private void closeSession() {
        if (study == null) return;
        WebView old = study;
        study = null;
        ((android.view.ViewGroup) sessionPanel.getParent()).removeView(sessionPanel);
        sessionPanel.removeAllViews();
        sessionPanel = null;
        sessionStatus = null;
        old.stopLoading();
        old.destroy();
        webView.evaluateJavascript("window.tsSessionResult('closed')", null);
    }

    private void sessionAction(String action, String value) {
        if (webView == null || !isLocalAssetUrl(webView.getUrl())) return;
        if ("open".equals(action) && study == null) {
            sessionPanel = new android.widget.LinearLayout(this);
            sessionPanel.setOrientation(android.widget.LinearLayout.VERTICAL);
            sessionPanel.setBackgroundColor(BACKGROUND);
            sessionStatus = new TextView(this);
            sessionStatus.setTextColor(Color.WHITE);
            sessionStatus.setPadding(24,28,24,28);
            sessionStatus.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View view) { closeSession(); }
            });
            sessionPanel.addView(sessionStatus);
            study = new WebView(this);
            study.getSettings().setJavaScriptEnabled(true);
            study.getSettings().setDomStorageEnabled(true);
            study.getSettings().setAllowFileAccess(false);
            study.getSettings().setAllowContentAccess(false);
            study.getSettings().setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
            study.setWebViewClient(new WebViewClient() {
                @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                    return !"https".equalsIgnoreCase(req.getUrl().getScheme());
                }
            });
            sessionPanel.addView(study,new android.widget.LinearLayout.LayoutParams(-1,0,1));
            ((FrameLayout) webView.getParent()).addView(sessionPanel,new FrameLayout.LayoutParams(-1,-1));
            sessionStatus.setText("Stop  ·  Sign in and open a task");
            study.loadUrl("https://maths.sparx-learning.com/");
        } else if (study != null && "status".equals(action)) {
            sessionStatus.setText("Stop  ·  " + value);
        } else if (study != null && "step".equals(action)) {
            final WebView active = study;
            if (!active.hasWindowFocus() || active.getUrl() == null ||
                !active.getUrl().startsWith("https://maths.sparx-learning.com/")) {
                webView.evaluateJavascript("window.tsSessionResult(null)", null);
                return;
            }
            active.evaluateJavascript(value, new android.webkit.ValueCallback<String>() {
                @Override public void onReceiveValue(String result) {
                    if (study == active && webView != null) {
                        String data = org.json.JSONObject.quote(result == null ? "null" : result);
                        webView.evaluateJavascript("window.tsSessionResult(JSON.parse(" + data + "))", null);
                    }
                }
            });
        }
    }


    @SuppressWarnings("deprecation")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window window = getWindow();
        window.setStatusBarColor(BACKGROUND);
        window.setNavigationBarColor(BACKGROUND);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(BACKGROUND);

        webView = new WebView(this);
        webView.setBackgroundColor(BACKGROUND);
        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setDatabaseEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(true);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        settings.setLoadWithOverviewMode(true);
        settings.setUseWideViewPort(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setSupportMultipleWindows(false);
        settings.setJavaScriptCanOpenWindowsAutomatically(false);
        CookieManager.getInstance().setAcceptCookie(true);

        mobileBridge = new MobileBridge();
        webView.addJavascriptInterface(mobileBridge, JS_INTERFACE_NAME);

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request != null ? request.getUrl() : null;
                if (uri == null) {
                    return false;
                }
                String scheme = uri.getScheme();
                if ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme)) {
                    openInSystemBrowser(uri.toString());
                    return true;
                }
                if ("file".equalsIgnoreCase(scheme)) {
                    return !isLocalAssetUrl(uri.toString());
                }
                if ("about".equalsIgnoreCase(scheme)
                        || "data".equalsIgnoreCase(scheme)
                        || "blob".equalsIgnoreCase(scheme)
                        || "javascript".equalsIgnoreCase(scheme)) {
                    return false;
                }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                if (url != null && url.startsWith(ASSET_BASE_URL) && errorView != null && webView != null) {
                    errorView.setVisibility(View.GONE);
                    webView.setVisibility(View.VISIBLE);
                }
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                super.onReceivedError(view, request, error);
                if (request != null && request.isForMainFrame()) {
                    showLoadError();
                }
            }
        });

        // A bare WebView does not show window.alert / window.confirm /
        // window.prompt dialogs, which would leave their JsResult pending (the
        // launcher's profile deletion relies on window.confirm). Present native
        // framework dialogs and always deliver exactly one JsResult.
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onJsAlert(WebView view, String url, String message, final JsResult result) {
                if (isFinishing() || isDestroyed()) {
                    result.cancel();
                    return true;
                }
                final JsResultGate gate = new JsResultGate(result);
                new AlertDialog.Builder(MainActivity.this)
                        .setTitle("TurboSparx")
                        .setMessage(message == null ? "" : message)
                        .setCancelable(false)
                        .setPositiveButton(android.R.string.ok, new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                gate.confirm();
                            }
                        })
                        .setOnCancelListener(new DialogInterface.OnCancelListener() {
                            @Override
                            public void onCancel(DialogInterface dialog) {
                                gate.cancel();
                            }
                        })
                        .show();
                return true;
            }

            @Override
            public boolean onJsConfirm(WebView view, String url, String message, final JsResult result) {
                if (isFinishing() || isDestroyed()) {
                    result.cancel();
                    return true;
                }
                final JsResultGate gate = new JsResultGate(result);
                new AlertDialog.Builder(MainActivity.this)
                        .setTitle("TurboSparx")
                        .setMessage(message == null ? "" : message)
                        .setCancelable(false)
                        .setPositiveButton(android.R.string.ok, new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                gate.confirm();
                            }
                        })
                        .setNegativeButton(android.R.string.cancel, new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                gate.cancel();
                            }
                        })
                        .setOnCancelListener(new DialogInterface.OnCancelListener() {
                            @Override
                            public void onCancel(DialogInterface dialog) {
                                gate.cancel();
                            }
                        })
                        .show();
                return true;
            }

            @Override
            public boolean onJsPrompt(WebView view, String url, String message, String defaultValue,
                    final JsPromptResult result) {
                if (isFinishing() || isDestroyed()) {
                    result.cancel();
                    return true;
                }
                final EditText input = new EditText(MainActivity.this);
                input.setSingleLine(true);
                if (defaultValue != null) {
                    input.setText(defaultValue);
                    input.setSelection(input.getText().length());
                }
                final JsPromptResultGate gate = new JsPromptResultGate(result);
                new AlertDialog.Builder(MainActivity.this)
                        .setTitle("TurboSparx")
                        .setMessage(message == null ? "" : message)
                        .setView(input)
                        .setCancelable(false)
                        .setPositiveButton(android.R.string.ok, new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                gate.confirm(input.getText() == null ? "" : input.getText().toString());
                            }
                        })
                        .setNegativeButton(android.R.string.cancel, new DialogInterface.OnClickListener() {
                            @Override
                            public void onClick(DialogInterface dialog, int which) {
                                gate.cancel();
                            }
                        })
                        .setOnCancelListener(new DialogInterface.OnCancelListener() {
                            @Override
                            public void onCancel(DialogInterface dialog) {
                                gate.cancel();
                            }
                        })
                        .show();
                return true;
            }
        });

        root.addView(webView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));

        errorView = new TextView(this);
        errorView.setText("TurboSparx could not load its local app files.\n\nPlease reinstall TurboSparx, then tap here to retry.");
        errorView.setTextColor(Color.rgb(244, 244, 245));
        errorView.setTextSize(16f);
        errorView.setGravity(Gravity.CENTER);
        errorView.setPadding(48, 48, 48, 48);
        errorView.setBackgroundColor(BACKGROUND);
        errorView.setVisibility(View.GONE);
        errorView.setOnClickListener(new View.OnClickListener() {
            @Override
            public void onClick(View v) {
                errorView.setVisibility(View.GONE);
                webView.setVisibility(View.VISIBLE);
                loadLocalApp();
            }
        });
        root.addView(errorView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));

        setContentView(root);
        if (savedInstanceState == null || webView.restoreState(savedInstanceState) == null) {
            loadLocalApp();
        }
    }

    private void loadLocalApp() {
        if (webView != null) {
            webView.loadUrl(APP_URL);
        }
    }

    private static boolean isLocalAssetUrl(String url) {
        return url != null && url.startsWith(ASSET_BASE_URL);
    }

    private static boolean isHttpUrl(String url) {
        if (url == null) {
            return false;
        }
        String trimmed = url.trim();
        if (trimmed.isEmpty()) {
            return false;
        }
        Uri uri = Uri.parse(trimmed);
        String scheme = uri.getScheme();
        if (!"http".equalsIgnoreCase(scheme) && !"https".equalsIgnoreCase(scheme)) {
            return false;
        }
        String host = uri.getHost();
        return host != null && !host.isEmpty();
    }

    private void openInSystemBrowser(String url) {
        if (!isHttpUrl(url)) {
            return;
        }
        try {
            Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url.trim()));
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(intent);
        } catch (ActivityNotFoundException ignored) {
            // No browser is installed; keep the standalone app usable.
        } catch (Exception ignored) {
            // Never let an external link crash the app.
        }
    }

    private void showLoadError() {
        if (errorView != null && webView != null) {
            webView.setVisibility(View.GONE);
            errorView.setVisibility(View.VISIBLE);
        }
    }

    /** Delivers a JsResult exactly once even if a dialog fires extra callbacks. */
    private static final class JsResultGate {
        private final JsResult result;
        private boolean settled;

        JsResultGate(JsResult result) {
            this.result = result;
        }

        void confirm() {
            if (settled) {
                return;
            }
            settled = true;
            result.confirm();
        }

        void cancel() {
            if (settled) {
                return;
            }
            settled = true;
            result.cancel();
        }
    }

    /** Delivers a JsPromptResult exactly once with the entered text or cancel. */
    private static final class JsPromptResultGate {
        private final JsPromptResult result;
        private boolean settled;

        JsPromptResultGate(JsPromptResult result) {
            this.result = result;
        }

        void confirm(String value) {
            if (settled) {
                return;
            }
            settled = true;
            result.confirm(value == null ? "" : value);
        }

        void cancel() {
            if (settled) {
                return;
            }
            settled = true;
            result.cancel();
        }
    }

    /** JavaScript bridge exposed to the bundled UI as window.TurboSparxMobile. */
    private final class MobileBridge {
        @JavascriptInterface
        public void openExternal(final String url) {
            if (!isHttpUrl(url)) {
                return;
            }
            final String target = url.trim();
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    openInSystemBrowser(target);
                }
            });
        }

        @JavascriptInterface
        public void session(final String action, final String value) {
            runOnUiThread(new Runnable() {
                @Override public void run() { sessionAction(action, value); }
            });
        }

        @JavascriptInterface
        public String getPlatform() {
            return "android";
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (webView != null) {
            webView.saveState(outState);
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (study != null) { closeSession(); return; }
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        closeSession();
        if (webView != null) {
            webView.removeJavascriptInterface(JS_INTERFACE_NAME);
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
