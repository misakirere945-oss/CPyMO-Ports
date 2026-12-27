#!/usr/bin/env python3
"""Replay the Symbian movie guard and focus callback against the real input backend."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
app = (root / 'sdl_exit_fix/EBasicApp.cpp').read_text()
ws = app.split('void CEBasicAppUi::HandleWsEventL(', 1)[1].split('#ifdef S60V3', 1)[1].split('#endif', 1)[0]
focus = app.split('void CEBasicAppUi::HandleForegroundEventL(', 1)[1].split('#ifdef S60V3', 1)[1].split('#endif', 1)[0]
probe = r'''
#include "cpymo/cpymo_engine.h"
cpymo_engine engine;
bool cpymo_ui_enabled(const cpymo_engine *e) { (void)e; return false; }
int snapshot(void) {
    cpymo_input x = cpymo_input_snapshot();
    return x.cancel + 2*x.menu + 4*x.down + 8*x.queued_navigation;
}
'''
events = r'''
#include <SDL/SDL.h>
#include <cassert>
#include <cstdio>
typedef int TInt;
typedef bool TBool;
enum { EEventKeyDown, EEventKeyUp, EEventKey, EEventFocusLost, KAknUidValueEndKeyCloseEvent,
       EStdKeyDevice0=160, EStdKeyDevice1, EStdKeyNo, EStdKeyNkp0, EStdKeyDownArrow };
struct Event {
    int iScanCode, iCode, iRepeats;
    Event *Key() { return this; }
};
static bool movie, query;
static const bool current_video = true;
static bool cpymo_s60_movie_active() { return movie; }
static bool cpymo_s60_native_query_open() { return query; }
static void cpymo_s60_movie_note_background() {}
static bool cpymo_s60_handle_selector_end_key() { return false; }
static bool cpymo_s60_selector_mode() { return false; }
struct CEikAppUi { static void HandleWsEventL(Event &, int) {} };
extern "C" void cpymo_s60_input_focus(bool);
extern "C" void cpymo_s60_input_consumed_release(int);
extern "C" void cpymo_s60_input_reset();
extern "C" bool cpymo_s60_input_key_event(int, bool);
extern "C" int snapshot();
// SDL 1.2 filters duplicate transitions before posting keyboard events.
static int SDL_PrivateKeyboard(Uint8 state, SDL_keysym *key) {
    Uint8 *keys=SDL_GetKeyState(NULL);
    if (keys[key->sym]==state) return 0;
    keys[key->sym]=state;
    SDL_Event e={};
    e.key.type=state==SDL_PRESSED ? SDL_KEYDOWN : SDL_KEYUP;
    e.key.keysym=*key; e.key.state=state;
    assert(SDL_PushEvent(&e)==0);
    return 1;
}
static void SDL_ResetKeyboard() {
    for(int k=0;k<SDLK_LAST;k++) if(SDL_GetKeyState(NULL)[k]) {
        SDL_keysym key={}; key.sym=(SDLKey)k;
        SDL_PrivateKeyboard(SDL_RELEASED,&key);
    }
}
static const bool EFalse=false;
static void EPOC_GenerateKeyEvent(bool, int scan, bool down, bool) {
    assert(scan==EStdKeyDownArrow && !down);
    SDL_keysym key={}; key.sym=SDLK_DOWN;
    SDL_PrivateKeyboard(SDL_RELEASED,&key);
}
static void foreground(bool aForeground) {
''' + focus + r'''
}
static void ws(int type, int scan) {
    Event aEvent={scan,0,0}; int aDestination=0;
''' + ws + r'''
    if (type==EEventKeyDown || type==EEventKeyUp) {
        SDL_keysym key={};
        // The real EBasicApp.cpp block above handles Device1 and returns.
        // Only the left softkey and the direction use this SDL fallback.
        assert(scan==EStdKeyDownArrow || scan==EStdKeyDevice0);
        key.sym=scan==EStdKeyDownArrow ? SDLK_DOWN : SDLK_SPACE;
        SDL_PrivateKeyboard(type==EEventKeyDown ? SDL_PRESSED : SDL_RELEASED,&key);
    }
}
static void drain() {
    SDL_Event e;
    while(SDL_PeepEvents(&e,1,SDL_GETEVENT,SDL_KEYEVENTMASK)>0)
        cpymo_s60_input_key_event(e.key.keysym.sym,e.type==SDL_KEYDOWN);
}
static void check_key(int scan, int button, int timing) {
    ws(EEventKeyDown,scan); drain();
    if(scan==EStdKeyDevice1) assert(SDL_GetKeyState(NULL)[SDLK_ESCAPE]);
    assert(snapshot()==(8|button));
    if(timing<3 || timing==5) {
        movie=true;
        ws(EEventFocusLost,0); foreground(false);
        if(timing==5) {
            // A port may have already forgotten SDL state. A discarded
            // synthetic key-up still cannot rearm a physical hold.
            SDL_ResetKeyboard();
            SDL_Event e;
            while(SDL_PeepEvents(&e,1,SDL_GETEVENT,SDL_EVENTMASK(SDL_KEYUP))>0) {}
        }
        if(timing==0) ws(EEventKeyUp,scan);
        foreground(true);
        if(timing==1) ws(EEventKeyUp,scan);
        movie=false;
        cpymo_s60_input_reset();
        if(timing==5) {
            assert(scan==EStdKeyDevice1 && button==1);
            assert(!cpymo_s60_input_key_event(SDLK_ESCAPE,true));
        }
        if(timing==2 || timing==5) ws(EEventKeyUp,scan);
    } else {
        cpymo_s60_input_reset(); query=true;
        if(timing==3) ws(EEventKeyUp,scan);
        else ws(EEventKeyDown,scan);
        query=false; cpymo_s60_input_reset();
        if(timing==4) ws(EEventKeyUp,scan);
    }
    drain(); assert(snapshot()==0);
    ws(EEventKeyDown,scan); ws(EEventKeyUp,scan); drain();
    const int first=snapshot();
    if(first!=(8|button))
        fprintf(stderr,"First fresh tap lost (scan %d, timing %d, value %d)\n",scan,timing,first);
    assert(first==(8|button));
    assert(snapshot()==8 && snapshot()==0);
}
int main() {
    assert(SDL_Init(SDL_INIT_VIDEO)==0);
    cpymo_s60_input_focus(true);
    for(int i=0;i<3;i++) check_key(EStdKeyDevice1,1,i);
    puts("PASS: actual movie guard rearms right softkey before and after foreground and player close");
    for(int i=0;i<3;i++) check_key(EStdKeyDownArrow,4,i);
    puts("PASS: a physical direction release after movie focus loss rearms the first fresh navigation");
    for(int i=3;i<5;i++) {
        check_key(EStdKeyDevice1,1,i);
        check_key(EStdKeyDevice0,2,i);
    }
    check_key(EStdKeyDownArrow,4,3);
    puts("PASS: native query consumes softkey releases without losing the next tap");
    check_key(EStdKeyDevice1,1,5);
    puts("PASS: consumed physical release rearms the key even when SDL filters it as a duplicate");
    SDL_Quit();
}
'''
with tempfile.TemporaryDirectory() as d:
    tmp = Path(d)
    (tmp/'probe.c').write_text(probe)
    (tmp/'events.cpp').write_text(events)
    flags = ['-O1', '-g', '-DS60V3', '-DSCREEN_BPP=16', '-DDISABLE_FFMPEG_AUDIO',
             '-DDISABLE_AUDIO', '-DDISABLE_MOVIE', '-DEXIT_TO_GAME_SELECTOR',
             '-I'+str(root/'source'), '-I'+(sys.argv[1] if len(sys.argv)>1 else '/usr/include')]
    if os.environ.get('CPYMO_TEST_SANITIZERS') == '1':
        flags += ['-fsanitize=address,undefined', '-fno-omit-frame-pointer']
    subprocess.run(['cc', '-std=gnu99', *flags, '-c', 'probe.c',
                    root/'source/cpymo-backends/sdl1/cpymo_backend_input.c'], cwd=tmp, check=True)
    subprocess.run(['c++', '-std=c++98', *flags, 'events.cpp', 'cpymo_backend_input.o',
                    'probe.o', '-l:libSDL-1.2.so.0', '-o', 'check'], cwd=tmp, check=True)
    subprocess.run(['./check'], cwd=tmp, shell=False, check=True,
                   env=dict(os.environ, SDL_VIDEODRIVER='dummy'))
