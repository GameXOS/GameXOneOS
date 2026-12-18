package com.gamexos.desktop;

/** Pure input-status policy. Peripheral information remains local to the app. */
final class InputPolicy {
    static final int TOUCH=1, KEYBOARD=2, MOUSE=4, TOUCHPAD=8;
    private InputPolicy(){}
    static int flags(boolean touch,boolean keyboard,boolean mouse,boolean touchpad) {
        return (touch?TOUCH:0)|(keyboard?KEYBOARD:0)|(mouse?MOUSE:0)|(touchpad?TOUCHPAD:0);
    }
    static String label(int flags){
        StringBuilder s=new StringBuilder();
        if((flags&TOUCH)!=0)s.append("Touch");
        if((flags&KEYBOARD)!=0)append(s,"Keyboard");
        if((flags&MOUSE)!=0)append(s,"Mouse");
        if((flags&TOUCHPAD)!=0)append(s,"Touchpad");
        return s.length()==0?"No input devices reported":s.toString();
    }
    private static void append(StringBuilder s,String value){if(s.length()>0)s.append(" · ");s.append(value);}
    static int dockIconDp(int widthDp) { return widthDp>=600?42:36; }
}
