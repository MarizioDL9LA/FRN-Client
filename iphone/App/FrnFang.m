#import "FrnFang.h"

@implementation FrnFang
+ (NSString *)versuche:(void (NS_NOESCAPE ^)(void))was {
    @try {
        was();
        return nil;
    } @catch (NSException *e) {
        return e.reason ?: e.name;
    }
}
@end
