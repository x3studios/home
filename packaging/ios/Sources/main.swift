import Foundation
import UIKit
import WebKit

/// TurboSparx companion app for iOS.
/// Opens the official TurboSparx website and download hub in a full-screen
/// WKWebView. The desktop study workflow runs in the Windows, macOS, Linux and
/// ChromeOS packages.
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

final class WebViewController: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private static let homeURL = URL(string: "https://x3studios.github.io/home/")!
    private var webView: WKWebView!

    override func viewDidLoad() {
        super.viewDidLoad()
        let background = UIColor(red: 7.0 / 255.0, green: 7.0 / 255.0, blue: 8.0 / 255.0, alpha: 1.0)
        view.backgroundColor = background

        let configuration = WKWebViewConfiguration()
        configuration.allowsInlineMediaPlayback = true
        webView = WKWebView(frame: view.bounds, configuration: configuration)
        webView.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.backgroundColor = background
        webView.isOpaque = false
        view.addSubview(webView)
        loadHome()
    }

    override var preferredStatusBarStyle: UIStatusBarStyle {
        return .lightContent
    }

    private func loadHome() {
        webView.load(URLRequest(url: WebViewController.homeURL))
    }

    func webView(
        _ webView: WKWebView,
        decidePolicyFor navigationAction: WKNavigationAction,
        decisionHandler: @escaping (WKNavigationActionPolicy) -> Void
    ) {
        if let url = navigationAction.request.url,
           url.host == "github.com",
           url.path.contains("/releases/download/") {
            UIApplication.shared.open(url, options: [:], completionHandler: nil)
            decisionHandler(.cancel)
            return
        }
        decisionHandler(.allow)
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        let nsError = error as NSError
        if nsError.domain == NSURLErrorDomain && nsError.code == NSURLErrorCancelled {
            return
        }
        showOfflinePage()
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        let nsError = error as NSError
        if nsError.domain == NSURLErrorDomain && nsError.code == NSURLErrorCancelled {
            return
        }
        showOfflinePage()
    }

    func webView(
        _ webView: WKWebView,
        createWebViewWith configuration: WKWebViewConfiguration,
        for navigationAction: WKNavigationAction,
        windowFeatures: WKWindowFeatures
    ) -> WKWebView? {
        if navigationAction.targetFrame == nil, let url = navigationAction.request.url {
            webView.load(URLRequest(url: url))
        }
        return nil
    }

    private func showOfflinePage() {
        let html = """
        <!doctype html>
        <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
        <style>
        html,body{margin:0;height:100%;background:#070708;color:#f4f4f5;font:16px -apple-system,system-ui,sans-serif}
        body{display:flex;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}
        h2{margin:0 0 8px;font-size:24px}p{color:#a1a1aa;line-height:1.5}a{color:#60a5fa}
        </style></head>
        <body><div><h2>TurboSparx</h2>
        <p>TurboSparx needs an internet connection.<br>Check your connection, then retry.</p>
        <p><a href="https://x3studios.github.io/home/">Retry</a></p></div></body></html>
        """
        webView.loadHTMLString(html, baseURL: nil)
    }
}

UIApplicationMain(CommandLine.argc, CommandLine.unsafeArgv, nil, NSStringFromClass(AppDelegate.self))
