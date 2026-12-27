#ifndef RM_MODEL_H
#define RM_MODEL_H
#include "rm_core.h"
/* x: see CF and FF in software/ml/train.py. p: probability of each class. Result: class, or -1 when not sure. */
RM_API int rm_classify_config(const float x[4], float p[4]);
RM_API int rm_classify_fault(const float x[10], float p[5]);
#endif
