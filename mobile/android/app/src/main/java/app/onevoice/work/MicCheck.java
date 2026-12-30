package app.onevoice.work;

import android.media.*;
import android.os.SystemClock;
import java.util.Arrays;
import java.util.function.BooleanSupplier;

final class MicCheck {
    private static final int RATE=16000;
    private static final int FORMAT=AudioFormat.ENCODING_PCM_16BIT;
    static String run(android.content.Context app,BooleanSupplier active, Runnable playing) {
        short[] pcm=new short[RATE*5];
        try {
            int size=AudioRecord.getMinBufferSize(RATE, AudioFormat.CHANNEL_IN_MONO,FORMAT);
            if(size<=0||!active.getAsBoolean())return "failed";
            if(app.checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)
                    !=android.content.pm.PackageManager.PERMISSION_GRANTED)return "permission";
            AudioRecord input=new AudioRecord(MediaRecorder.AudioSource.MIC,RATE,
                    AudioFormat.CHANNEL_IN_MONO,FORMAT,Math.max(size,8192));
            try {
                if(input.getState()!=AudioRecord.STATE_INITIALIZED)return "failed";
                input.startRecording();
                long end=SystemClock.elapsedRealtime()+7000;
                for(int pos=0;pos<pcm.length;){
                    if(!active.getAsBoolean()||SystemClock.elapsedRealtime()>=end)return "failed";
                    int n=input.read(pcm,pos,Math.min(1600,pcm.length-pos),AudioRecord.READ_NON_BLOCKING);
                    if(n<0)return "failed";
                    if(n==0)SystemClock.sleep(15);
                    pos+=n;
                }
            } finally {input.release();}
            int peak=0;
            for(short x:pcm)peak=Math.max(peak,Math.abs((int)x));
            if(peak<50)return "silent";
            if(!active.getAsBoolean())return "cancel";
            AudioTrack output=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    .setAudioFormat(new AudioFormat.Builder().setSampleRate(RATE).setEncoding(FORMAT)
                    .setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                    .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(pcm.length*2).build();
            try {
                if(output.write(pcm,0,pcm.length)!=pcm.length||!active.getAsBoolean())return "failed";
                playing.run();output.play();
                long end=SystemClock.elapsedRealtime()+6200;
                while(output.getPlaybackHeadPosition()<pcm.length){
                    if(!active.getAsBoolean()||SystemClock.elapsedRealtime()>end)return "failed";
                    SystemClock.sleep(25);
                }
                return "micDone";
            } finally {output.release();}
        } catch(SecurityException revoked) {
            return "permission";
        } finally {Arrays.fill(pcm,(short)0);}
    }
}
