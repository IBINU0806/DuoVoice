package app.onevoice.work;

import android.content.Context;

// The lightweight build delegates recognition to the mobile OS.
final class LocalSpeech {
    static final boolean INCLUDED=false;
    void start(Context c, String first, String second, String force,Runnable processing,Callback cb){throw new UnsupportedOperationException();}
    interface Callback {void result(String code,String text,String error);}
    void cancel(){}
    void unload(){}
    void finish(){}
    void release(){}
}
