#import <Foundation/Foundation.h>

/// AVFoundation meldet manche Fehler als Objective-C-Ausnahme; Swift kann die nicht fangen und die App stuerzt ab.
@interface FrnFang : NSObject
/// nil = hat geklappt, sonst der Grund.
+ (nullable NSString *)versuche:(void (NS_NOESCAPE ^ _Nonnull)(void))was;
@end
