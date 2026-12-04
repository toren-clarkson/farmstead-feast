package io.farmsteadfeast;

import com.google.gson.*;
import com.mojang.serialization.JsonOps;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.*;
import org.bukkit.*;
import org.bukkit.block.BlockFace;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Marker;
import org.bukkit.event.*;
import org.bukkit.event.world.EntitiesLoadEvent;
import org.bukkit.persistence.PersistentDataType;
import java.lang.reflect.Field;
import java.util.*;

/** Source ordered village rules, with canonical crops initialized when generated entities load. */
final class VillageGeneration implements Listener {
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final Colonies colonies;
    private final JsonObject spec;
    private final Map<StructureProcessorList,List<StructureProcessor>> originals=new IdentityHashMap<>();
    private static final String PREFIX="farmstead_feast.village.";
    private static final Set<String> KINDS=Set.of("organic_compost","rich_soil","rich_soil_farmland","brown_mushroom_colony","cabbages","onions","tomatoes");
    private final Field listField;
    VillageGeneration(FarmsteadFeast plugin,Crates blocks,Colonies colonies,JsonObject spec)throws ReflectiveOperationException{
        this.plugin=plugin;this.blocks=blocks;this.colonies=colonies;this.spec=spec;listField=StructureProcessorList.class.getDeclaredField("list");listField.setAccessible(true);
    }
    void start(){install();for(var world:Bukkit.getWorlds())for(var entity:world.getEntities())queue(entity);}
    void close(){try{for(var entry:originals.entrySet())listField.set(entry.getKey(),entry.getValue());originals.clear();}catch(IllegalAccessException error){throw new IllegalStateException(error);}}
    void install(){
        close();var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var registry=server.registryAccess().lookupOrThrow(Registries.PROCESSOR_LIST);
        try{for(var entry:spec.getAsJsonObject("targets").entrySet()){
            var target=registry.getValue(Identifier.parse(entry.getKey()));if(target==null)continue;var rules=new ArrayList<ProcessorRule>();
            for(var value:spec.getAsJsonObject("rules").getAsJsonArray(entry.getValue().getAsString())){
                var row=value.getAsJsonObject();String crop=switch(row.get("output").getAsString()){case "cabbage_crop"->"cabbages";case "onion_crop"->"onions";case "tomato_crop"->"tomatoes";default->throw new IllegalArgumentException("Unknown village crop");};
                var json=new JsonObject();var predicate=new JsonObject();predicate.addProperty("predicate_type","minecraft:random_block_match");predicate.addProperty("block","minecraft:"+row.get("input").getAsString());predicate.add("probability",row.get("chance"));json.add("input_predicate",predicate);
                json.add("location_predicate",JsonParser.parseString("{\"predicate_type\":\"minecraft:always_true\"}"));json.addProperty("output_state","minecraft:air");
                var modifier=new JsonObject();modifier.addProperty("type","minecraft:append_static");var tag=new JsonObject();tag.addProperty("farmstead_crop",crop);modifier.add("data",tag);json.add("block_entity_modifier",modifier);
                rules.add(ProcessorRule.CODEC.parse(JsonOps.INSTANCE,json).getOrThrow());
            }
            originals.put(target,target.list());var updated=new ArrayList<>(target.list());updated.add(new Crops(rules));listField.set(target,List.copyOf(updated));
        }}catch(IllegalAccessException error){throw new IllegalStateException(error);}
    }
    static final class Crops extends RuleProcessor {
        Crops(List<ProcessorRule> rules){super(rules);}
        @Override public List<StructureTemplate.StructureBlockInfo> finalizeProcessing(ServerLevelAccessor level,BlockPos origin,BlockPos pivot,List<StructureTemplate.StructureBlockInfo> original,List<StructureTemplate.StructureBlockInfo> processed,StructurePlaceSettings settings){
            for(var info:processed){if(info.nbt()==null||!info.nbt().contains("farmstead_crop")||(settings.getBoundingBox()!=null&&!settings.getBoundingBox().isInside(info.pos())))continue;
                var marker=EntityTypes.MARKER.create(level.getLevel(),EntitySpawnReason.STRUCTURE);if(marker==null)throw new IllegalStateException("Cannot create village crop marker");
                marker.setPos(info.pos().getX()+.5,info.pos().getY(),info.pos().getZ()+.5);marker.addTag(PREFIX+info.nbt().getStringOr("farmstead_crop",""));level.addFreshEntity(marker);
            }return processed;
        }
    }
    @EventHandler public void reload(io.papermc.paper.event.server.ServerResourcesReloadedEvent event){Bukkit.getScheduler().runTask(plugin,this::install);}
    @EventHandler public void loaded(EntitiesLoadEvent event){for(var entity:event.getEntities())queue(entity);}
    @EventHandler public void added(com.destroystokyo.paper.event.entity.EntityAddToWorldEvent event){queue(event.getEntity());}
    private void queue(Entity entity){if(entity instanceof Marker&&entity.getScoreboardTags().stream().anyMatch(tag->KINDS.stream().anyMatch(kind->tag.equals(PREFIX+kind))))Bukkit.getScheduler().runTask(plugin,()->initialize(entity));}
    private int property(Entity entity,String name,int fallback){String prefix=PREFIX+name+"=";for(String tag:entity.getScoreboardTags())if(tag.startsWith(prefix))return Integer.parseInt(tag.substring(prefix.length()));return fallback;}
    void initialize(Entity marker){
        if(!marker.isValid())return;String name=KINDS.stream().filter(kind->marker.getScoreboardTags().contains(PREFIX+kind)).findFirst().orElse(null);if(name==null)return;
        var block=marker.getLocation().getBlock();
        if(Set.of("cabbages","onions","tomatoes").contains(name)){
            if(block.getType()==Material.AIR){String function=switch(name){case "cabbages"->"farmstead_feast:crops/cabbage/place";case "onions"->"farmstead_feast:crops/onion/place";default->"cnk:seeds/tomato/place";};QuietCommands.run("execute as "+marker.getUniqueId()+" at @s run function "+function);}
        }else{
            Material expected=switch(name){case "organic_compost"->Material.BARREL;case "rich_soil"->Material.DIRT;case "rich_soil_farmland"->Material.FARMLAND;default->Material.BROWN_MUSHROOM;};
            if(block.getType()==expected&&blocks.kind(block)==null){var display=blocks.create(block,name,plugin.item("farmstead_feast:"+name),BlockFace.UP,false);
                if(name.equals("organic_compost"))display.getPersistentDataContainer().set(new NamespacedKey(plugin,"compost_stage"),PersistentDataType.INTEGER,property(marker,"composting",0));
                if(name.equals("brown_mushroom_colony"))colonies.setAge(block,property(marker,"age",0));
                if(name.equals("rich_soil_farmland")){var data=(org.bukkit.block.data.type.Farmland)block.getBlockData();data.setMoisture(property(marker,"moisture",7));block.setBlockData(data,false);}
            }
        }
        marker.remove();
    }
}
