#pragma once
#include <stdint.h>
// Digit labels 0..4 select A..E; 5 means FLOOD. -1 means invalid generation.
int inferRoute(const char* prompt);
unsigned runtimeWorkspaceBytes();
