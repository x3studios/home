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
     "    session: function (op, value) { window.webkit.messageHandlers.turbosparxMobile.postMessage({action:'session', op:op, value:value}); },\n"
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

@interface TurboSparxWebViewController : UIViewController <WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler, NSURLSessionTaskDelegate>
@property (strong, nonatomic) WKWebView *webView;
@property (strong, nonatomic) WKWebView *study;
@property (strong, nonatomic) UIButton *stopButton;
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

- (void)viewDidLayoutSubviews {
    [super viewDidLayoutSubviews];
    if (!self.study) return;
    CGRect box = self.view.safeAreaLayoutGuide.layoutFrame;
    self.stopButton.frame = CGRectMake(box.origin.x,box.origin.y,box.size.width,48);
    self.study.frame = CGRectMake(box.origin.x,box.origin.y+48,box.size.width,MAX(0,box.size.height-48));
}

- (void)stopSession {
    [self.study stopLoading];
    [self.study removeFromSuperview];
    [self.stopButton removeFromSuperview];
    self.study = nil;
    self.stopButton = nil;
    [self.webView evaluateJavaScript:@"window.tsSessionResult('closed')" completionHandler:nil];
}

// Provider requests stay in the local dashboard. Never forward keys on redirects.
- (void)URLSession:(NSURLSession *)session task:(NSURLSessionTask *)task
 willPerformHTTPRedirection:(NSHTTPURLResponse *)response newRequest:(NSURLRequest *)request
 completionHandler:(void (^)(NSURLRequest *))completionHandler {
    completionHandler(nil);
}

- (void)requestAnswer:(NSString *)value {
    NSDictionary *args = [NSJSONSerialization JSONObjectWithData:[value dataUsingEncoding:NSUTF8StringEncoding] options:0 error:nil];
    if (![args isKindOfClass:NSDictionary.class] || ![args[@"url"] isKindOfClass:NSString.class] ||
        ![args[@"body"] isKindOfClass:NSString.class] || ![args[@"id"] isKindOfClass:NSNumber.class] ||
        ![args[@"headers"] isKindOfClass:NSDictionary.class]) return;
    NSURL *url = [NSURL URLWithString:args[@"url"]];
    if (![url.scheme isEqualToString:@"https"] || !url.host || url.port || url.user || url.password ||
        ![@[@"generativelanguage.googleapis.com",@"api.openai.com",@"api.deepseek.com"] containsObject:url.host]) return;
    NSMutableURLRequest *request = [NSMutableURLRequest requestWithURL:url];
    request.HTTPMethod = @"POST";
    request.timeoutInterval = 28;
    request.HTTPBody = [args[@"body"] dataUsingEncoding:NSUTF8StringEncoding];
    [request setValue:@"application/json" forHTTPHeaderField:@"Content-Type"];
    NSString *field = [url.host isEqualToString:@"generativelanguage.googleapis.com"] ? @"x-goog-api-key" : @"Authorization";
    NSString *key = args[@"headers"][field];
    if (![key isKindOfClass:NSString.class] || [key rangeOfCharacterFromSet:NSCharacterSet.newlineCharacterSet].location != NSNotFound) return;
    [request setValue:key forHTTPHeaderField:field];
    NSURLSession *client = [NSURLSession sessionWithConfiguration:NSURLSessionConfiguration.ephemeralSessionConfiguration delegate:self delegateQueue:NSOperationQueue.mainQueue];
    WKWebView *active = self.study;
    [[client dataTaskWithRequest:request completionHandler:^(NSData *data, NSURLResponse *response, NSError *error) {
        if (self.study != active) return;
        NSInteger status = [(NSHTTPURLResponse *)response statusCode];
        NSString *encoded = (data && data.length < 1048576) ? [data base64EncodedStringWithOptions:0] : @"";
        NSString *reply = [NSString stringWithFormat:@"window.tsProviderResult(%ld,%ld,'%@')",(long)[args[@"id"] integerValue],(long)status,encoded];
        [self.webView evaluateJavaScript:reply completionHandler:nil];
    }] resume];
    [client finishTasksAndInvalidate];
}

- (void)sessionAction:(NSString *)op value:(NSString *)value {
    if ([op isEqualToString:@"open"] && !self.study) {
        self.study = [[WKWebView alloc] initWithFrame:CGRectZero configuration:[WKWebViewConfiguration new]];
        self.study.navigationDelegate = self;
        self.stopButton = [UIButton buttonWithType:UIButtonTypeSystem];
        self.stopButton.backgroundColor = TurboSparxBackground();
        [self.stopButton setTitle:@"Stop  ·  Sign in and open a task" forState:UIControlStateNormal];
        [self.stopButton addTarget:self action:@selector(stopSession) forControlEvents:UIControlEventTouchUpInside];
        [self.view addSubview:self.study];
        [self.view addSubview:self.stopButton];
        [self.view setNeedsLayout];
        [self.study loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:@"https://maths.sparx-learning.com/"]]];
    } else if ([op isEqualToString:@"answer"] && self.study) {
        [self requestAnswer:value];
    } else if ([op isEqualToString:@"status"] && self.study) {
        [self.stopButton setTitle:[@"Stop  ·  " stringByAppendingString:value] forState:UIControlStateNormal];
    } else if ([op isEqualToString:@"step"] && self.study) {
        WKWebView *active = self.study;
        if (UIApplication.sharedApplication.applicationState != UIApplicationStateActive ||
            ![active.URL.absoluteString hasPrefix:@"https://maths.sparx-learning.com/"]) {
            [self.webView evaluateJavaScript:@"window.tsSessionResult(null)" completionHandler:nil];
            return;
        }
        [active evaluateJavaScript:value completionHandler:^(id result, NSError *error) {
            if (self.study != active) return;
            NSData *data = [NSJSONSerialization dataWithJSONObject:@[result ?: NSNull.null] options:0 error:nil];
            NSString *json = [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding];
            [self.webView evaluateJavaScript:[NSString stringWithFormat:@"window.tsSessionResult((%@)[0])",json] completionHandler:nil];
        }];
    }
}

// MARK: - WKScriptMessageHandler (window.TurboSparxMobile bridge)

- (void)userContentController:(WKUserContentController *)userContentController
      didReceiveScriptMessage:(WKScriptMessage *)message {
    if (![message.name isEqualToString:TurboSparxBridgeName] || ![message.body isKindOfClass:[NSDictionary class]]) {
        return;
    }
    NSDictionary *body = (NSDictionary *)message.body;
    NSString *action = [body[@"action"] isKindOfClass:[NSString class]] ? body[@"action"] : nil;
    if ([action isEqualToString:@"session"]) {
        if (message.frameInfo.isMainFrame && [self isLocalAppURL:self.webView.URL] &&
            [body[@"op"] isKindOfClass:NSString.class] && [body[@"value"] isKindOfClass:NSString.class])
            [self sessionAction:body[@"op"] value:body[@"value"]];
        return;
    }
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
    if (webView == self.study) {
        decisionHandler([url.scheme.lowercaseString isEqualToString:@"https"] ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
        return;
    }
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
    if (webView == self.study) return;
    [self handleNavigationFailure:error];
}

- (void)webView:(WKWebView *)webView didFailNavigation:(WKNavigation *)navigation withError:(NSError *)error {
    if (webView == self.study) return;
    [self handleNavigationFailure:error];
}

- (void)webViewWebContentProcessDidTerminate:(WKWebView *)webView {
    if (self.study) [self stopSession];
    if (webView != self.webView) return;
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
