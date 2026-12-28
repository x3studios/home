import Foundation
import UIKit
import WebKit

/// Standalone TurboSparx app for iOS (iPhone and iPad).
///
/// The complete TurboSparx UI is bundled inside the app under www/ and runs
/// locally in a full-screen WKWebView with on-device localStorage state.
/// No PC is required. Pairing with TurboSparx on a home PC over home Wi-Fi is
/// optional. Links to external http/https pages open in the system browser.
@objc(AppDelegate)
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        let window = UIWindow(frame: UIScreen.main.bounds)
        window.backgroundColor = UIColor(red: 7.0 / 255.0, green: 7.0 / 255.0, blue: 8.0 / 255.0, alpha: 1.0)
        window.rootViewController = WebViewController()
        window.makeKeyAndVisible()
        self.window = window
        return true
    }
}

/// Breaks the WKUserContentController -> handler -> controller retain cycle.
private final class WeakScriptMessageHandler: NSObject, WKScriptMessageHandler {
    weak var delegate: WKScriptMessageHandler?

    init(delegate: WKScriptMessageHandler) {
        self.delegate = delegate
    }

    func userContentController(
        _ userContentController: WKUserContentController,
        didReceive message: WKScriptMessage
    ) {
        delegate?.userContentController(userContentController, didReceive: message)
    }
}

final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    private static let background = UIColor(red: 7.0 / 255.0, green: 7.0 / 255.0, blue: 8.0 / 255.0, alpha: 1.0)
    private static let bridgeName = "turbosparxMobile"
    private static let bridgeScript = """
    (function () {
      if (window.TurboSparxMobile) { return; }
      window.TurboSparxMobile = {
        openExternal: function (url) {
          try {
            window.webkit.messageHandlers.turbosparxMobile.postMessage({
              action: 'openExternal',
              url: String(url || '')
            });
          } catch (err) {}
        },
        getPlatform: function () { return 'ios'; }
      };
    })();
    """
    private var webView: WKWebView!

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = WebViewController.background

        let configuration = WKWebViewConfiguration()
        configuration.allowsInlineMediaPlayback = true
        configuration.preferences.javaScriptEnabled = true
        configuration.defaultWebpagePreferences.allowsContentJavaScript = true
        let userContentController = configuration.userContentController
        userContentController.add(
            WeakScriptMessageHandler(delegate: self),
            name: WebViewController.bridgeName
        )
        userContentController.addUserScript(
            WKUserScript(
                source: WebViewController.bridgeScript,
                injectionTime: .atDocumentStart,
                forMainFrameOnly: true
            )
        )

        webView = WKWebView(frame: view.bounds, configuration: configuration)
        webView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.backgroundColor = WebViewController.background
        webView.isOpaque = false
        view.addSubview(webView)
        loadApp()
    }

    override var preferredStatusBarStyle: UIStatusBarStyle {
        return .lightContent
    }

    private func loadApp() {
        guard let indexURL = Bundle.main.url(
            forResource: "index",
            withExtension: "html",
            subdirectory: "www"
        ) else {
            showLoadErrorPage()
            return
        }
        let wwwURL = indexURL.deletingLastPathComponent()
        webView.loadFileURL(indexURL, allowingReadAccessTo: wwwURL)
    }

    private func bundledWWWDirectoryURL() -> URL? {
        return Bundle.main.url(forResource: "www", withExtension: nil)?.standardizedFileURL
    }

    private func isLocalAppURL(_ url: URL) -> Bool {
        guard url.isFileURL, let root = bundledWWWDirectoryURL() else {
            return false
        }
        let rootPath = root.path
        let rootPrefix = rootPath.hasSuffix("/") ? rootPath : rootPath + "/"
        let targetPath = url.standardizedFileURL.path
        return targetPath == rootPath || targetPath.hasPrefix(rootPrefix)
    }

    /// Validate http/https URLs and hand them to the system browser.
    @discardableResult
    private func openExternalURL(_ rawURL: String) -> Bool {
        let trimmed = rawURL.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let url = URL(string: trimmed),
              let scheme = url.scheme?.lowercased(),
              scheme == "http" || scheme == "https",
              let host = url.host,
              !host.isEmpty else {
            return false
        }
        DispatchQueue.main.async {
            UIApplication.shared.open(url, options: [:], completionHandler: nil)
        }
        return true
    }

    // MARK: - WKScriptMessageHandler (window.TurboSparxMobile bridge)

    func userContentController(
        _ userContentController: WKUserContentController,
        didReceive message: WKScriptMessage
    ) {
        guard message.name == WebViewController.bridgeName,
              let body = message.body as? [String: Any],
              let action = body["action"] as? String else {
            return
        }
        switch action {
        case "openExternal":
            if let rawURL = body["url"] as? String {
                openExternalURL(rawURL)
            }
        case "reload":
            loadApp()
        default:
            break
        }
    }

    // MARK: - WKUIDelegate (native JavaScript dialogs)

    func webView(
        _ webView: WKWebView,
        runJavaScriptAlertPanelWithMessage message: String,
        initiatedByFrame frame: WKFrameInfo,
        completionHandler: @escaping () -> Void
    ) {
        var completed = false
        let finish: () -> Void = {
            guard !completed else { return }
            completed = true
            completionHandler()
        }
        presentJsDialog(
            title: "TurboSparx",
            message: message,
            actions: [
                UIAlertAction(title: "OK", style: .default) { _ in finish() }
            ],
            onCancel: finish
        )
    }

    func webView(
        _ webView: WKWebView,
        runJavaScriptConfirmPanelWithMessage message: String,
        initiatedByFrame frame: WKFrameInfo,
        completionHandler: @escaping (Bool) -> Void
    ) {
        var completed = false
        let confirm: () -> Void = {
            guard !completed else { return }
            completed = true
            completionHandler(true)
        }
        let cancel: () -> Void = {
            guard !completed else { return }
            completed = true
            completionHandler(false)
        }
        presentJsDialog(
            title: "TurboSparx",
            message: message,
            actions: [
                UIAlertAction(title: "Cancel", style: .cancel) { _ in cancel() },
                UIAlertAction(title: "OK", style: .default) { _ in confirm() }
            ],
            onCancel: cancel
        )
    }

    /// Presents a native alert for window.alert/window.confirm. If it cannot be
    /// shown, `onCancel` still resolves the dialog so the JS call never hangs.
    private func presentJsDialog(
        title: String,
        message: String,
        actions: [UIAlertAction],
        onCancel: @escaping () -> Void
    ) {
        let show = { [weak self] in
            guard let self = self, self.viewIfLoaded?.window != nil else {
                onCancel()
                return
            }
            let alert = UIAlertController(title: title, message: message, preferredStyle: .alert)
            for action in actions {
                alert.addAction(action)
            }
            var presenter: UIViewController = self
            while let next = presenter.presentedViewController {
                presenter = next
            }
            presenter.present(alert, animated: true, completion: nil)
        }
        if Thread.isMainThread {
            show()
        } else {
            DispatchQueue.main.async(execute: show)
        }
    }

    // MARK: - WKNavigationDelegate

    func webView(
        _ webView: WKWebView,
        decidePolicyFor navigationAction: WKNavigationAction,
        decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
    ) {
        guard let url = navigationAction.request.url else {
            decisionHandler(.allow)
            return
        }
        let scheme = url.scheme?.lowercased() ?? ""
        if scheme == "http" || scheme == "https" {
            openExternalURL(url.absoluteString)
            decisionHandler(.cancel)
            return
        }
        if scheme == "file" {
            decisionHandler(isLocalAppURL(url) ? .allow : .cancel)
            return
        }
        if scheme == "about" || scheme == "data" || scheme == "blob" {
            decisionHandler(.allow)
            return
        }
        decisionHandler(.cancel)
    }

    func webView(
        _ webView: WKWebView,
        createWebViewWith configuration: WKWebViewConfiguration,
        for navigationAction: WKNavigationAction,
        windowFeatures: WKWindowFeatures
    ) -> WKWebView? {
        // External http/https links are cancelled and opened in the system
        // browser by decidePolicyFor. Keep local asset links in this web view.
        if let url = navigationAction.request.url, isLocalAppURL(url) {
            webView.load(URLRequest(url: url))
        }
        return nil
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        handleNavigationFailure(error)
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        handleNavigationFailure(error)
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        loadApp()
    }

    private func handleNavigationFailure(_ error: Error) {
        let nsError = error as NSError
        if nsError.domain == NSURLErrorDomain && nsError.code == NSURLErrorCancelled {
            return
        }
        if nsError.domain == "WebKitErrorDomain" && nsError.code == 102 {
            return
        }
        showLoadErrorPage()
    }

    /// Local fallback shown only if the bundled index.html is missing or fails.
    private func showLoadErrorPage() {
        let html = """
        <!doctype html>
        <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
        <style>
        html,body{margin:0;height:100%;background:#070708;color:#f4f4f5;font:16px -apple-system,system-ui,sans-serif}
        body{display:flex;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}
        h2{margin:0 0 8px;font-size:24px}p{color:#a1a1aa;line-height:1.5}
        button{margin-top:8px;padding:10px 18px;border-radius:10px;border:1px solid #3f3f46;background:#18181b;color:#f4f4f5;font:inherit}
        </style></head>
        <body><div><h2>TurboSparx</h2>
        <p>TurboSparx could not load its local app files.<br>Please reinstall the app, then try again.</p>
        <p><button type="button" onclick="window.webkit.messageHandlers.turbosparxMobile.postMessage({action:'reload'});">Retry</button></p></div></body></html>
        """
        webView.loadHTMLString(html, baseURL: nil)
    }
}

UIApplicationMain(CommandLine.argc, CommandLine.unsafeArgv, nil, NSStringFromClass(AppDelegate.self))
