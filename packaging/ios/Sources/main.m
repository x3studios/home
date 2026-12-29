#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#import <WebKit/WebKit.h>

/// Objective-C build of the standalone TurboSparx iOS app.
///
/// The complete TurboSparx UI is bundled inside the app under www/ and runs
/// locally in a full-screen WKWebView with on-device localStorage state.
/// This source mirrors packaging/ios/Sources/main.swift so the release
/// workflow can build the IPA on Linux without waiting for a macOS runner.

static UIColor *TurboSparxBackground(void) {
    return [UIColor colorWithRed:7.0 / 255.0 green:7.0 / 255.0 blue:8.0 / 255.0 alpha:1.0];
}

static NSString *const TurboSparxBridgeName = @"turbosparxMobile";
static NSString *const TurboSparxBridgeScript =
    @"(function () {\n"
     "  if (window.TurboSparxMobile) { return; }\n"
     "  window.TurboSparxMobile = {\n"
     "    openExternal: function (url) {\n"
     "      try {\n"
     "        window.webkit.messageHandlers.turbosparxMobile.postMessage({\n"
     "          action: 'openExternal',\n"
     "          url: String(url || '')\n"
     "        });\n"
     "      } catch (err) {}\n"
     "    },\n"
     "    getPlatform: function () { return 'ios'; }\n"
     "  };\n"
     "})();";

@interface TurboSparxAppDelegate : UIResponder <UIApplicationDelegate>
@property (strong, nonatomic) UIWindow *window;
@end

@interface TurboSparxWeakScriptMessageHandler : NSObject <WKScriptMessageHandler>
@property (weak, nonatomic) id<WKScriptMessageHandler> delegate;
- (instancetype)initWithDelegate:(id<WKScriptMessageHandler>)delegate;
@end

@implementation TurboSparxWeakScriptMessageHandler
- (instancetype)initWithDelegate:(id<WKScriptMessageHandler>)delegate {
    self = [super init];
    if (self) {
        _delegate = delegate;
    }
    return self;
}
- (void)userContentController:(WKUserContentController *)userContentController
      didReceiveScriptMessage:(WKScriptMessage *)message {
    [self.delegate userContentController:userContentController didReceiveScriptMessage:message];
}
@end

@interface TurboSparxWebViewController : UIViewController <WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler>
@property (strong, nonatomic) WKWebView *webView;
@end

@implementation TurboSparxWebViewController

- (void)viewDidLoad {
    [super viewDidLoad];
    self.view.backgroundColor = TurboSparxBackground();

    WKWebViewConfiguration *configuration = [[WKWebViewConfiguration alloc] init];
    configuration.allowsInlineMediaPlayback = YES;
    configuration.preferences.javaScriptEnabled = YES;
    configuration.defaultWebpagePreferences.allowsContentJavaScript = YES;
    WKUserContentController *userContentController = configuration.userContentController;
    [userContentController addScriptMessageHandler:[[TurboSparxWeakScriptMessageHandler alloc] initWithDelegate:self]
                                              name:TurboSparxBridgeName];
    [userContentController addUserScript:[[WKUserScript alloc] initWithSource:TurboSparxBridgeScript
                                                               injectionTime:WKUserScriptInjectionTimeAtDocumentStart
                                                            forMainFrameOnly:YES]];

    self.webView = [[WKWebView alloc] initWithFrame:self.view.bounds configuration:configuration];
    self.webView.autoresizingMask = UIViewAutoresizingFlexibleWidth | UIViewAutoresizingFlexibleHeight;
    self.webView.navigationDelegate = self;
    self.webView.UIDelegate = self;
    self.webView.backgroundColor = TurboSparxBackground();
    self.webView.opaque = NO;
    [self.view addSubview:self.webView];
    [self loadApp];
}

- (UIStatusBarStyle)preferredStatusBarStyle {
    return UIStatusBarStyleLightContent;
}

- (void)loadApp {
    NSURL *indexURL = [[NSBundle mainBundle] URLForResource:@"index" withExtension:@"html" subdirectory:@"www"];
    if (!indexURL) {
        [self showLoadErrorPage];
        return;
    }
    NSURL *wwwURL = [indexURL URLByDeletingLastPathComponent];
    [self.webView loadFileURL:indexURL allowingReadAccessToURL:wwwURL];
}

- (NSURL *)bundledWWWDirectoryURL {
    NSURL *url = [[NSBundle mainBundle] URLForResource:@"www" withExtension:nil];
    return [url URLByStandardizingPath];
}

- (BOOL)isLocalAppURL:(NSURL *)url {
    if (!url.isFileURL) {
        return NO;
    }
    NSURL *root = [self bundledWWWDirectoryURL];
    if (!root) {
        return NO;
    }
    NSString *rootPath = root.path;
    NSString *rootPrefix = [rootPath hasSuffix:@"/"] ? rootPath : [rootPath stringByAppendingString:@"/"];
    NSString *targetPath = [[url URLByStandardizingPath] path];
    return [targetPath isEqualToString:rootPath] || [targetPath hasPrefix:rootPrefix];
}

/// Validate http/https URLs and hand them to the system browser.
- (BOOL)openExternalURL:(NSString *)rawURL {
    NSString *trimmed = [rawURL stringByTrimmingCharactersInSet:[NSCharacterSet whitespaceAndNewlineCharacterSet]];
    NSURL *url = [NSURL URLWithString:trimmed];
    NSString *scheme = url.scheme.lowercaseString;
    if (!url || !scheme || !([scheme isEqualToString:@"http"] || [scheme isEqualToString:@"https"]) || !url.host || url.host.length == 0) {
        return NO;
    }
    dispatch_async(dispatch_get_main_queue(), ^{
        [[UIApplication sharedApplication] openURL:url options:@{} completionHandler:nil];
    });
    return YES;
}

// MARK: - WKScriptMessageHandler (window.TurboSparxMobile bridge)

- (void)userContentController:(WKUserContentController *)userContentController
      didReceiveScriptMessage:(WKScriptMessage *)message {
    if (![message.name isEqualToString:TurboSparxBridgeName] || ![message.body isKindOfClass:[NSDictionary class]]) {
        return;
    }
    NSDictionary *body = (NSDictionary *)message.body;
    NSString *action = [body[@"action"] isKindOfClass:[NSString class]] ? body[@"action"] : nil;
    if ([action isEqualToString:@"openExternal"]) {
        NSString *rawURL = [body[@"url"] isKindOfClass:[NSString class]] ? body[@"url"] : nil;
        if (rawURL) {
            [self openExternalURL:rawURL];
        }
    } else if ([action isEqualToString:@"reload"]) {
        [self loadApp];
    }
}

// MARK: - WKUIDelegate (native JavaScript dialogs)

- (void)webView:(WKWebView *)webView
    runJavaScriptAlertPanelWithMessage:(NSString *)message
    initiatedByFrame:(WKFrameInfo *)frame
    completionHandler:(void (^)(void))completionHandler {
    __block BOOL completed = NO;
    void (^finish)(void) = ^{
        if (!completed) {
            completed = YES;
            completionHandler();
        }
    };
    [self presentJsDialogWithTitle:@"TurboSparx"
                           message:message
                           actions:@[[UIAlertAction actionWithTitle:@"OK" style:UIAlertActionStyleDefault handler:^(UIAlertAction *action) { finish(); }]]
                          onCancel:finish];
}

- (void)webView:(WKWebView *)webView
    runJavaScriptConfirmPanelWithMessage:(NSString *)message
    initiatedByFrame:(WKFrameInfo *)frame
    completionHandler:(void (^)(BOOL result))completionHandler {
    __block BOOL completed = NO;
    void (^confirm)(void) = ^{
        if (!completed) {
            completed = YES;
            completionHandler(YES);
        }
    };
    void (^cancel)(void) = ^{
        if (!completed) {
            completed = YES;
            completionHandler(NO);
        }
    };
    [self presentJsDialogWithTitle:@"TurboSparx"
                           message:message
                           actions:@[
                               [UIAlertAction actionWithTitle:@"Cancel" style:UIAlertActionStyleCancel handler:^(UIAlertAction *action) { cancel(); }],
                               [UIAlertAction actionWithTitle:@"OK" style:UIAlertActionStyleDefault handler:^(UIAlertAction *action) { confirm(); }]
                           ]
                          onCancel:cancel];
}

/// Presents a native alert for window.alert/window.confirm. If it cannot be
/// shown, `onCancel` still resolves the dialog so the JS call never hangs.
- (void)presentJsDialogWithTitle:(NSString *)title
                         message:(NSString *)message
                         actions:(NSArray<UIAlertAction *> *)actions
                        onCancel:(void (^)(void))onCancel {
    void (^show)(void) = ^{
        if (!self.viewLoaded || self.view.window == nil) {
            onCancel();
            return;
        }
        UIAlertController *alert = [UIAlertController alertControllerWithTitle:title
                                                                       message:message
                                                                preferredStyle:UIAlertControllerStyleAlert];
        for (UIAlertAction *action in actions) {
            [alert addAction:action];
        }
        UIViewController *presenter = self;
        while (presenter.presentedViewController) {
            presenter = presenter.presentedViewController;
        }
        [presenter presentViewController:alert animated:YES completion:nil];
    };
    if ([NSThread isMainThread]) {
        show();
    } else {
        dispatch_async(dispatch_get_main_queue(), show);
    }
}

// MARK: - WKNavigationDelegate

- (void)webView:(WKWebView *)webView
    decidePolicyForNavigationAction:(WKNavigationAction *)navigationAction
    decisionHandler:(void (^)(WKNavigationActionPolicy))decisionHandler {
    NSURL *url = navigationAction.request.URL;
    if (!url) {
        decisionHandler(WKNavigationActionPolicyAllow);
        return;
    }
    NSString *scheme = url.scheme.lowercaseString ?: @"";
    if ([scheme isEqualToString:@"http"] || [scheme isEqualToString:@"https"]) {
        [self openExternalURL:url.absoluteString];
        decisionHandler(WKNavigationActionPolicyCancel);
        return;
    }
    if ([scheme isEqualToString:@"file"]) {
        decisionHandler([self isLocalAppURL:url] ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
        return;
    }
    if ([scheme isEqualToString:@"about"] || [scheme isEqualToString:@"data"] || [scheme isEqualToString:@"blob"]) {
        decisionHandler(WKNavigationActionPolicyAllow);
        return;
    }
    decisionHandler(WKNavigationActionPolicyCancel);
}

- (WKWebView *)webView:(WKWebView *)webView
    createWebViewWithConfiguration:(WKWebViewConfiguration *)configuration
    forNavigationAction:(WKNavigationAction *)navigationAction
    windowFeatures:(WKWindowFeatures *)windowFeatures {
    // External http/https links are cancelled and opened in the system
    // browser by decidePolicyFor. Keep local asset links in this web view.
    NSURL *url = navigationAction.request.URL;
    if (url && [self isLocalAppURL:url]) {
        [webView loadRequest:[NSURLRequest requestWithURL:url]];
    }
    return nil;
}

- (void)webView:(WKWebView *)webView didFailProvisionalNavigation:(WKNavigation *)navigation withError:(NSError *)error {
    [self handleNavigationFailure:error];
}

- (void)webView:(WKWebView *)webView didFailNavigation:(WKNavigation *)navigation withError:(NSError *)error {
    [self handleNavigationFailure:error];
}

- (void)webViewWebContentProcessDidTerminate:(WKWebView *)webView {
    [self loadApp];
}

- (void)handleNavigationFailure:(NSError *)error {
    if ([error.domain isEqualToString:NSURLErrorDomain] && error.code == NSURLErrorCancelled) {
        return;
    }
    if ([error.domain isEqualToString:@"WebKitErrorDomain"] && error.code == 102) {
        return;
    }
    [self showLoadErrorPage];
}

/// Local fallback shown only if the bundled index.html is missing or fails.
- (void)showLoadErrorPage {
    NSString *html =
        @"<!doctype html>\n"
         "<html><head><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
         "<style>\n"
         "html,body{margin:0;height:100%;background:#070708;color:#f4f4f5;font:16px -apple-system,system-ui,sans-serif}\n"
         "body{display:flex;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}\n"
         "h2{margin:0 0 8px;font-size:24px}p{color:#a1a1aa;line-height:1.5}\n"
         "button{margin-top:8px;padding:10px 18px;border-radius:10px;border:1px solid #3f3f46;background:#18181b;color:#f4f4f5;font:inherit}\n"
         "</style></head>\n"
         "<body><div><h2>TurboSparx</h2>\n"
         "<p>TurboSparx could not load its local app files.<br>Please reinstall the app, then try again.</p>\n"
         "<p><button type=\"button\" onclick=\"window.webkit.messageHandlers.turbosparxMobile.postMessage({action:'reload'});\">Retry</button></p></div></body></html>";
    [self.webView loadHTMLString:html baseURL:nil];
}

@end

@implementation TurboSparxAppDelegate

- (BOOL)application:(UIApplication *)application
    didFinishLaunchingWithOptions:(NSDictionary<UIApplicationLaunchOptionsKey, id> *)launchOptions {
    UIWindow *window = [[UIWindow alloc] initWithFrame:[UIScreen mainScreen].bounds];
    window.backgroundColor = TurboSparxBackground();
    window.rootViewController = [[TurboSparxWebViewController alloc] init];
    [window makeKeyAndVisible];
    self.window = window;
    return YES;
}

@end

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass([TurboSparxAppDelegate class]));
    }
}
