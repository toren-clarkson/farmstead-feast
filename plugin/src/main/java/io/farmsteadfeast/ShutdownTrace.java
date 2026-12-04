package io.farmsteadfeast;

import java.nio.file.*;
import jdk.jfr.Recording;
import jdk.jfr.consumer.RecordingFile;

/** Record only the JVM shutdown event and its exit stack, without periodic sampling. */
final class ShutdownTrace {
    static void start(FarmsteadFeast plugin){
        try{
            var folder=plugin.getDataFolder().toPath();Files.createDirectories(folder);var path=folder.resolve("last-shutdown.jfr");
            if(Files.isRegularFile(path)&&Files.size(path)>0)try(var file=new RecordingFile(path)){
                while(file.hasMoreEvents()){
                    var event=file.readEvent();if(!event.getEventType().getName().equals("jdk.Shutdown"))continue;
                    var text=new StringBuilder(event.getString("reason"));var stack=event.getStackTrace();
                    if(stack!=null)for(var frame:stack.getFrames())text.append("\n  at ").append(frame.getMethod().getType().getName()).append('.').append(frame.getMethod().getName()).append(':').append(frame.getLineNumber());
                    Files.writeString(folder.resolve("last-shutdown.txt"),text.toString(),java.nio.charset.StandardCharsets.UTF_8);plugin.getLogger().info("Previous JVM shutdown: "+event.getString("reason"));
                }
            }
            var recording=new Recording();recording.setName("FarmsteadFeast shutdown cause");recording.enable("jdk.Shutdown").withStackTrace();recording.setDestination(path);recording.setDumpOnExit(true);recording.start();
        }catch(java.io.IOException|RuntimeException error){plugin.getLogger().log(java.util.logging.Level.WARNING,"Could not record JVM shutdown cause",error);}
    }
}
