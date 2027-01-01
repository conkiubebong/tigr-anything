package main

/*
#include <jni.h>
*/
import "C"

//export Java_org_sample_Engine_nativeRequest
func Java_org_sample_Engine_nativeRequest(env *C.JNIEnv, clazz C.jclass, handle C.jlong) C.jint {
	return 0
}

//export Java_org_sample_Engine_drop_1cache
func Java_org_sample_Engine_drop_1cache(env *C.JNIEnv, clazz C.jclass) {}

func main() {}
