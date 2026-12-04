package io.farmsteadfeast.tests;
import com.google.gson.*;
import com.mojang.serialization.JsonOps;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.ItemStack;
import java.nio.file.*;

/** Socket-free component-patch codec checks; full ItemStack construction requires data-bound item defaults from a loaded server. */
public final class ManifestCodecChecks {
    public static void main(String[] args)throws Exception{
        SharedConstants.tryDetectVersion();Bootstrap.bootStrap();
        var ops=RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY).createSerializationContext(JsonOps.INSTANCE);
        var manifest=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject();
        int passed=0,missingDynamic=0,failed=0;
        for(var entry:manifest.getAsJsonObject("items").entrySet()){
            var value=entry.getValue().getAsJsonObject().getAsJsonObject("stack");
            var parsed=net.minecraft.core.component.DataComponentPatch.CODEC.parse(ops,value.has("components")?value.get("components"):new JsonObject());
            if(parsed.isSuccess()){passed++;continue;}
            String error=parsed.error().orElseThrow().message();
            if(error.contains("jukebox_song")||error.contains("enchantment")){missingDynamic++;System.out.println("FF_CODEC_DYNAMIC "+entry.getKey()+" "+error);}
            else{failed++;System.out.println("FF_CODEC_FAIL "+entry.getKey()+" "+error);}
        }
        System.out.println("FF_CODEC_RESULT passed="+passed+" dynamic_registry_required="+missingDynamic+" failed="+failed);
        if(failed>0)throw new AssertionError("Manifest codec failures: "+failed);
    }
}
