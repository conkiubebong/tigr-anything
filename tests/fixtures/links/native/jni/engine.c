#include <jni.h>
/* Java_org_sample_Engine_missing() {} */
JNIEXPORT jint JNICALL
Java_org_sample_Engine_start(JNIEnv *env, jclass clazz, jint value) { return value; }

void Java_org_sample_Engine_reset_1all(JNIEnv *env, jobject self) {}

static void handle_registered(JNIEnv *env, jclass clazz, jlong handle) {}
static const JNINativeMethod table[] = {
    {"registered", "(J)V", (void *) handle_registered},
};
jint JNI_OnLoad(JavaVM *vm, void *reserved) {
    jclass found = (*env)->FindClass(env, "org/sample/Engine");
    (*env)->RegisterNatives(env, found, table, 1);
    return 0;
}
