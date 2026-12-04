package io.farmsteadfeast;

import com.google.gson.*;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.levelgen.Heightmap;
import org.bukkit.*;
import org.bukkit.block.data.Bisected;
import org.bukkit.craftbukkit.generator.CraftLimitedRegion;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.event.*;
import org.bukkit.event.world.WorldInitEvent;
import org.bukkit.generator.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Source patch algorithms executed through Paper's bounded population region. */
final class WildGeneration extends BlockPopulator implements Listener {
    private final Crates blocks;
    private final JsonObject configured,placed,modifiers,states;
    private final Map<String,ItemStack> prototypes;
    private final NamespacedKey ageKey;
    WildGeneration(FarmsteadFeast plugin,Crates blocks,JsonObject wild,JsonObject colonies){
        this.blocks=blocks;configured=wild.getAsJsonObject("configured");placed=wild.getAsJsonObject("placed");modifiers=wild.getAsJsonObject("modifiers");states=wild.getAsJsonObject("states").deepCopy();
        for(var entry:colonies.getAsJsonObject("states").entrySet())states.add(entry.getKey(),entry.getValue());
        var items=new HashMap<String,ItemStack>();for(String name:states.keySet())items.put(name,plugin.item("farmstead_feast:"+name));prototypes=Map.copyOf(items);ageKey=new NamespacedKey(plugin,"colony_age");
    }
    void start(){for(var world:Bukkit.getWorlds())add(world);}
    void close(){for(var world:Bukkit.getWorlds())world.getPopulators().remove(this);}
    private void add(World world){if(!world.getPopulators().contains(this))world.getPopulators().add(this);}
    @EventHandler public void world(WorldInitEvent e){add(e.getWorld());}
    private boolean biome(JsonElement rule,net.minecraft.core.Holder<net.minecraft.world.level.biome.Biome> biome){
        if(rule==null)return false;
        if(rule.isJsonArray()){for(var part:rule.getAsJsonArray())if(biome(part,biome))return true;return false;}
        String id=rule.getAsString();return id.startsWith("#")?biome.is(TagKey.create(Registries.BIOME,Identifier.parse(id.substring(1)))):biome.is(Identifier.parse(id));
    }
    boolean allows(JsonObject rule,net.minecraft.core.Holder<net.minecraft.world.level.biome.Biome> biome){
        float temperature=biome.value().climateSettings.temperature();
        return biome(rule.get("allowed_biomes"),biome)&&!biome(rule.get("denied_biomes"),biome)&&(!rule.has("min_temperature")||temperature>=rule.get("min_temperature").getAsFloat())&&(!rule.has("max_temperature")||temperature<=rule.get("max_temperature").getAsFloat());
    }
    @Override public void populate(WorldInfo info,Random random,int chunkX,int chunkZ,LimitedRegion region){
        var level=((CraftLimitedRegion)region).getHandle();
        for(var entry:modifiers.entrySet()){
            var rule=entry.getValue().getAsJsonObject();String feature=rule.get("features").getAsString().split(":",2)[1];var placement=placed.getAsJsonObject(feature).getAsJsonArray("placement");
            if(feature.equals("propelplant_patch")){
                if(info.getEnvironment()!=World.Environment.NETHER)continue;
                for(int i=0;i<8;i++){
                    var at=new BlockPos((chunkX<<4)+random.nextInt(16),info.getMinHeight()+random.nextInt(info.getMaxHeight()-info.getMinHeight()),(chunkZ<<4)+random.nextInt(16));
                    if(allows(rule,level.getBiome(at)))patch(region,configured.getAsJsonObject(feature),at,random);
                }continue;
            }
            int rarity=1,attempts=1;boolean fullHeight=false,square=false;
            for(var value:placement){var step=value.getAsJsonObject();String type=step.get("type").getAsString();if(type.equals("minecraft:rarity_filter"))rarity=step.get("chance").getAsInt();if(type.equals("minecraft:count"))attempts=step.get("count").getAsInt();if(type.equals("minecraft:height_range"))fullHeight=true;if(type.equals("minecraft:in_square"))square=true;}
            for(int attempt=0;attempt<attempts;attempt++){
                if(random.nextFloat()>=1f/rarity)continue;
                int x=(chunkX<<4)+(square?random.nextInt(16):0),z=(chunkZ<<4)+(square?random.nextInt(16):0),y=fullHeight?level.getLevel().getChunkSource().getGenerator().getMinY()+random.nextInt(level.getLevel().getChunkSource().getGenerator().getGenDepth()):level.getHeight(placement.toString().contains("WORLD_SURFACE")?Heightmap.Types.WORLD_SURFACE:Heightmap.Types.MOTION_BLOCKING,x,z);var at=new BlockPos(x,y,z);
                var biome=level.getBiome(at);if(!allows(rule,biome)||(!feature.equals("chorus_succulent")&&!feature.equals("patch_wild_ghost_peppers")&&!biome.is(TagKey.create(Registries.BIOME,Identifier.parse("minecraft:is_overworld")))))continue;
                patch(region,configured.getAsJsonObject(feature),at,random);
            }
        }
    }
    int patch(LimitedRegion region,JsonObject definition,BlockPos origin,Random random){
        if(definition.get("type").getAsString().equals("nethersdelight:propelplant")){
            int count=0;
            for(int x=-3;x<=3;x++)for(int z=-3;z<=3;z++)if(Math.abs(x)<2||Math.abs(z)<2)for(int y=-1;y<=1;y++){
                var at=origin.offset(x,y,z);
                if(!region.isInRegion(at.getX(),at.getY()-1,at.getZ())||!region.isInRegion(at.getX(),at.getY()+2,at.getZ()))continue;
                if(!Tag.NYLIUM.isTagged(region.getType(at.getX(),at.getY()-1,at.getZ()))||random.nextInt(3)!=0||!region.getType(at.getX(),at.getY(),at.getZ()).isAir())continue;
                int height=1;if(!random.nextBoolean()&&region.getType(at.getX(),at.getY()+1,at.getZ()).isAir())height=random.nextBoolean()||!region.getType(at.getX(),at.getY()+2,at.getZ()).isAir()?2:3;
                boolean pearl=random.nextBoolean();
                for(int n=0;n<height;n++)plant(region,at.above(n),"propelplant_cane",(n==0?1:0)+(n==height-1?2:0)+(n==height-1&&pearl?4:0));count++;
            }return count;
        }
        var config=definition.getAsJsonObject("config");String type=definition.get("type").getAsString();int tries=config.has("tries")?config.get("tries").getAsInt():config.get("count").getAsInt(),xz=config.has("xz_spread")?config.get("xz_spread").getAsInt()+1:8,y=config.has("y_spread")?config.get("y_spread").getAsInt()+1:1,count=0;
        if(type.equals("ends_delight:chorus_succulent")){
            var level=((CraftLimitedRegion)region).getHandle();
            for(int i=0;i<tries;i++){int x=origin.getX()+random.nextInt(8)-random.nextInt(8),z=origin.getZ()+random.nextInt(8)-random.nextInt(8),height=level.getHeight(Heightmap.Types.WORLD_SURFACE,x,z);
                if(!region.isInRegion(x,height-1,z)||!region.isInRegion(x,height,z)||!region.getType(x,height,z).isAir())continue;
                var at=new BlockPos(x,height,z);var floor=level.getBlockState(at.below());if(floor.getCollisionShape(level,at.below()).getFaceShape(net.minecraft.core.Direction.UP).isEmpty()&&!floor.isFaceSturdy(level,at.below(),net.minecraft.core.Direction.UP))continue;
                plant(region,at,"chorus_succulent",random.nextInt(3));count++;}
            return count;
        }
        if(type.equals("farmersdelight:wild_rice")){
            var level=((CraftLimitedRegion)region).getHandle();origin=new BlockPos(origin.getX(),level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG,origin.getX(),origin.getZ()),origin.getZ());
            for(int i=0;i<tries;i++){var at=offset(origin,random,xz,y);if(rice(region,at)){plant(region,at,"wild_rice",0);count++;}}return count;
        }
        if(type.equals("minecraft:random_patch")){for(int i=0;i<tries;i++)if(simple(region,config.getAsJsonObject("feature"),offset(origin,random,xz,y),random))count++;return count;}
        if(!type.equals("farmersdelight:wild_crop"))throw new IllegalArgumentException("Unsupported source patch: "+type);
        if(config.has("floor_feature"))for(int i=0;i<tries;i++)if(simple(region,config.getAsJsonObject("floor_feature"),offset(origin,random,xz,y),random))count++;
        for(int i=0;i<tries;i++)if(simple(region,config.getAsJsonObject("primary_feature"),offset(origin,random,xz-2,y),random))count++;
        for(int i=0;i<tries;i++)if(simple(region,config.getAsJsonObject("secondary_feature"),offset(origin,random,xz,y),random))count++;
        return count;
    }
    private static BlockPos offset(BlockPos origin,Random random,int xz,int y){return origin.offset(random.nextInt(xz)-random.nextInt(xz),random.nextInt(y)-random.nextInt(y),random.nextInt(xz)-random.nextInt(xz));}
    private boolean predicate(LimitedRegion region,JsonObject rule,BlockPos origin){
        String type=rule.get("type").getAsString();
        if(type.equals("minecraft:all_of")){for(var part:rule.getAsJsonArray("predicates"))if(!predicate(region,part.getAsJsonObject(),origin))return false;return true;}
        var at=origin;if(rule.has("offset")){var offset=rule.getAsJsonArray("offset");at=at.offset(offset.get(0).getAsInt(),offset.get(1).getAsInt(),offset.get(2).getAsInt());}
        if(!region.isInRegion(at.getX(),at.getY(),at.getZ()))return false;var state=((CraftLimitedRegion)region).getHandle().getBlockState(at);
        return switch(type){
            case "minecraft:matching_blocks"->{var values=rule.get("blocks");boolean match=false;for(var value:values.isJsonArray()?values.getAsJsonArray():array(values))if(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString().equals(value.getAsString())){match=true;break;}yield match;}
            case "minecraft:matching_block_tag"->{String tag=rule.get("tag").getAsString().replace("farmersdelight:","farmstead_feast:");yield state.is(TagKey.create(Registries.BLOCK,Identifier.parse(tag)));}
            case "minecraft:replaceable"->state.canBeReplaced();
            default->throw new IllegalArgumentException("Unsupported source patch predicate: "+type);
        };
    }
    private static JsonArray array(JsonElement value){var result=new JsonArray();result.add(value);return result;}
    private boolean simple(LimitedRegion region,JsonObject feature,BlockPos at,Random random){
        if(!region.isInRegion(at.getX(),at.getY(),at.getZ()))return false;
        for(var placement:feature.getAsJsonArray("placement")){var row=placement.getAsJsonObject();if(!row.get("type").getAsString().equals("minecraft:block_predicate_filter"))throw new IllegalArgumentException("Unsupported source patch placement");if(!predicate(region,row.getAsJsonObject("predicate"),at))return false;}
        var spec=feature.getAsJsonObject("feature");if(!spec.get("type").getAsString().equals("minecraft:simple_block"))throw new IllegalArgumentException("Unsupported source floor/plant feature");
        var provider=spec.getAsJsonObject("config").getAsJsonObject("to_place");int age=0;
        if(provider.get("type").getAsString().equals("minecraft:randomized_int_state_provider")){var values=provider.getAsJsonObject("values");age=values.get("min_inclusive").getAsInt()+random.nextInt(values.get("max_inclusive").getAsInt()-values.get("min_inclusive").getAsInt()+1);provider=provider.getAsJsonObject("source");}
        if(!provider.get("type").getAsString().equals("minecraft:simple_state_provider"))throw new IllegalArgumentException("Unsupported source plant state provider");
        var state=provider.getAsJsonObject("state");String name=state.get("Name").getAsString();if(state.has("Properties")&&state.getAsJsonObject("Properties").has("age"))age=state.getAsJsonObject("Properties").get("age").getAsInt();
        if(name.equals("farmersdelight:wild_ghost_peppers")){var floor=((CraftLimitedRegion)region).getHandle().getBlockState(at.below());if(!floor.is(net.minecraft.tags.BlockTags.DIRT)&&!floor.is(net.minecraft.tags.BlockTags.NYLIUM))return false;}
        if(name.startsWith("farmersdelight:")){plant(region,at,name.split(":",2)[1],age);return true;}
        var data=Bukkit.createBlockData(name);var nativeState=((org.bukkit.craftbukkit.block.data.CraftBlockData)data).getState();if(!nativeState.canSurvive(((CraftLimitedRegion)region).getHandle(),at))return false;
        region.setBlockData(at.getX(),at.getY(),at.getZ(),data);return true;
    }
    private boolean rice(LimitedRegion region,BlockPos at){
        if(!region.isInRegion(at.getX(),at.getY()-1,at.getZ())||!region.isInRegion(at.getX(),at.getY()+1,at.getZ()))return false;
        if(region.getType(at.getX(),at.getY(),at.getZ())!=Material.WATER||region.getType(at.getX(),at.getY()+1,at.getZ())!=Material.AIR)return false;
        var level=((CraftLimitedRegion)region).getHandle();var water=level.getFluidState(at);var floor=level.getBlockState(at.below());return water.is(net.minecraft.tags.FluidTags.WATER)&&water.getAmount()==8&&(floor.is(net.minecraft.tags.BlockTags.DIRT)||floor.is(net.minecraft.tags.BlockTags.SAND));
    }
    private void plant(LimitedRegion region,BlockPos at,String name,int age){
        var item=prototypes.get(name);if(item==null)throw new IllegalArgumentException("Source patch requires unimplemented plant: "+name);
        Material type=(name.equals("propelplant_cane")||(name.equals("chorus_succulent")||name.equals("gearo_berry")))?Material.BROWN_MUSHROOM:name.endsWith("_mushroom_colony")?(name.startsWith("brown")?Material.BROWN_MUSHROOM:Material.RED_MUSHROOM):name.equals("sandy_shrub")?Material.DEAD_BUSH:name.equals("wild_rice")?Material.SMALL_DRIPLEAF:Material.POPPY;
        var data=type.createBlockData();if(data instanceof org.bukkit.block.data.type.SmallDripleaf rice){rice.setHalf(Bisected.Half.BOTTOM);rice.setWaterlogged(true);var upper=(org.bukkit.block.data.type.SmallDripleaf)rice.clone();upper.setHalf(Bisected.Half.TOP);upper.setWaterlogged(false);region.setBlockData(at.getX(),at.getY()+1,at.getZ(),upper);}
        region.setBlockData(at.getX(),at.getY(),at.getZ(),data);
        region.spawn(new Location(region.getWorld(),at.getX()+.5,at.getY()+.5,at.getZ()+.5),ItemDisplay.class,display->{
            blocks.configure(display,name,item);if(name.endsWith("_mushroom_colony")||(name.equals("chorus_succulent")||name.equals("gearo_berry")))display.getPersistentDataContainer().set(ageKey,PersistentDataType.INTEGER,age);
            if(name.equals("propelplant_cane"))display.getPersistentDataContainer().set(new NamespacedKey("farmstead_feast","propel_pearl"),PersistentDataType.BYTE,(byte)((age&4)!=0?1:0));
            var variants=states.getAsJsonObject(name).getAsJsonObject("variants");var model=variants.getAsJsonObject(name.equals("propelplant_cane")?"stem="+((age&1)!=0)+",pearl="+((age&4)!=0)+",bud="+((age&2)!=0):(name.endsWith("_mushroom_colony")||(name.equals("chorus_succulent")||name.equals("gearo_berry")))?"age="+age:name.equals("wild_rice")?"half=lower":"");var shown=display.getItemStack();shown.setData(DataComponentTypes.ITEM_MODEL,Key.key(model.get("model").getAsString()));display.setItemStack(shown);
        });
    }
}
