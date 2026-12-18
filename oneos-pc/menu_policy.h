enum Target { WINDOWS = 1, ONEOS, RECOVERY };
enum Decision { WAIT, MOVED, REFUSED, OPEN_REPORT, TIMED_OUT, RETURN_FIRMWARE };
typedef struct { unsigned selected, ticks; } Menu;

// Only the embedded read-only report is available in this build.
static Menu initial_menu(unsigned preferred, unsigned seconds) {
    if (preferred != RECOVERY) preferred = RECOVERY;
    if (!seconds || seconds > 60) seconds = 5;
    return (Menu){preferred, seconds * 10};
}

static enum Decision step(Menu *menu, Key key) {
    if (!menu->ticks) return TIMED_OUT;
    if (key.scan == 23 || key.ch == 27) return RETURN_FIRMWARE;
    if (key.scan == 1 || key.scan == 2) {
        unsigned direction = key.scan == 1 ? 2 : 1;
        menu->selected = (menu->selected - 1 + direction) % 3 + 1;
        return MOVED;
    }
    unsigned target;
    if (key.ch >= '1' && key.ch <= '3') target = key.ch - '0';
    else if (key.ch == 13) target = menu->selected;
    else return WAIT;
    menu->selected = RECOVERY;
    return target == RECOVERY ? OPEN_REPORT : REFUSED;
}
