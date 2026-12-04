package io.farmsteadfeast;

import com.google.gson.*;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.BonemealableBlock;
import net.minecraft.world.level.block.BonemealSource;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.type.Farmland;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityChangeBlockEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.world.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Source compost/soil random ticks and native farmland interaction bridges. */
final class Soils implements Listener {
    private static final NamespacedKey MARKER=new NamespacedKey("farmsteadfeast","compost_marker");
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final Colonies colonies;
    private final WildPlants wild;
    private final Tomatoes tomatoes;
    private final JsonObject states,rules;
    private final double boostChance;
    private final NamespacedKey stageKey,preparedKey;
    private record Section(World world,int x,int y,int z) {}
    private final Map<Section,Map<Integer,Block>> sections=new HashMap<>();
    private boolean dirty=true,changingMoisture;
    private int clock;
    Soils(FarmsteadFeast plugin,Crates blocks,Colonies colonies,WildPlants wild,Tomatoes tomatoes,JsonObject spec){
        this.plugin=plugin;this.blocks=blocks;this.colonies=colonies;this.wild=wild;this.tomatoes=tomatoes;states=spec.getAsJsonObject("states");rules=spec.getAsJsonObject("rules");boostChance=spec.get("boost_chance").getAsDouble();
        stageKey=new NamespacedKey(plugin,"compost_stage");preparedKey=new NamespacedKey(plugin,"compost_comparator_stage");
    }
    void start(){Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,1);}
    void close(){sections.clear();}
    private boolean soil(Block block){return states.has(Objects.toString(blocks.kind(block),""));}
    private boolean compost(Block block){return "organic_compost".equals(blocks.kind(block));}
    private boolean farmland(Block block){return "rich_soil_farmland".equals(blocks.kind(block));}
    private int stage(ItemDisplay display){return Math.clamp(display.getPersistentDataContainer().getOrDefault(stageKey,PersistentDataType.INTEGER,0),0,7);}
    private static int local(Block block){return (block.getX()&15)|((block.getZ()&15)<<4)|((block.getY()&15)<<8);}
    private void rebuild(){
        sections.clear();for(var display:blocks.anchors()){
            if(!display.isValid())continue;var block=display.getLocation().getBlock();if(!soil(block)&&!colonies.isColony(block)&&!wild.propel(block))continue;
            sections.computeIfAbsent(new Section(block.getWorld(),block.getX()>>4,block.getY()>>4,block.getZ()>>4),key->new HashMap<>()).put(local(block),block);if(soil(block))render(block);else if(wild.propel(block))wild.render(block);else colonies.render(block);
        }dirty=false;
    }
    private void tick(){
        if(dirty||++clock%20==0)rebuild();
        for(var entry:sections.entrySet()){
            var section=entry.getKey();var world=section.world();if(!world.isChunkLoaded(section.x(),section.z()))continue;
            var level=((CraftWorld)world).getHandle();if(!level.isPositionEntityTicking(new BlockPos(section.x()<<4,section.y()<<4,section.z()<<4)))continue;
            int speed=world.getGameRuleValue(GameRule.RANDOM_TICK_SPEED);
            for(int i=0;i<speed;i++){var block=entry.getValue().get(level.getRandom().nextInt(4096));if(block!=null){if(soil(block))randomTick(block,level.getRandom());else if(wild.propel(block))wild.randomTick(block,level.getRandom());else colonies.randomTick(block,level.getRandom());}}
        }
    }
    private boolean listed(JsonArray values,Block block){
        String own=blocks.kind(block);String id=own==null?block.getType().getKey().toString():"farmstead_feast:"+own;
        for(var value:values){String key=value.getAsString();if(key.equals(id))return true;
            if(key.startsWith("#minecraft:")){var tag=Bukkit.getTag(Tag.REGISTRY_BLOCKS,NamespacedKey.fromString(key.substring(1)),Material.class);if(tag!=null&&tag.isTagged(block.getType()))return true;}
        }return false;
    }
    float chance(Block block){
        float chance=0;boolean water=false;int sky=0;var world=block.getWorld();var level=((CraftWorld)world).getHandle();
        for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)for(int z=-1;z<=1;z++){
            var near=block.getRelative(x,y,z);if(!world.isChunkLoaded(near.getX()>>4,near.getZ()>>4)||near.getY()<world.getMinHeight()||near.getY()+1>=world.getMaxHeight())continue;
            if(listed(rules.getAsJsonArray("compost_activators"),near))chance+=.02f;
            water|=level.getFluidState(new BlockPos(near.getX(),near.getY(),near.getZ())).is(FluidTags.WATER);sky=Math.max(sky,near.getRelative(BlockFace.UP).getLightFromSky());
        }
        return chance+(sky>12?.1f:.05f)+(water?.1f:0);
    }
    void randomTick(Block block,RandomSource random){
        var display=blocks.display(block);if(display==null||!display.isValid())return;String kind=blocks.kind(block);
        if("organic_compost".equals(kind)){
            if(random.nextFloat()<=chance(block)){int age=stage(display);if(age==7)blocks.transition(block,"rich_soil");else display.getPersistentDataContainer().set(stageKey,PersistentDataType.INTEGER,age+1);render(block);}return;
        }
        if("rich_soil_farmland".equals(kind)){
            if(block.getType()!=Material.FARMLAND)return;int moisture=((Farmland)block.getBlockData()).getMoisture();
            if(!hydrated(block)){if(moisture>0)moisture(block,moisture-1);}
            else if(moisture<7)moisture(block,7);else boost(block,random);return;
        }
        if(!"rich_soil".equals(kind)||block.getType()!=Material.DIRT)return;
        var above=block.getRelative(BlockFace.UP);if((above.getType()==Material.BROWN_MUSHROOM||above.getType()==Material.RED_MUSHROOM)&&colonies.convert(above)){dirty=true;return;}
        boost(block,random);
    }
    private boolean hydrated(Block block){
        var level=((CraftWorld)block.getWorld()).getHandle();var at=new BlockPos(block.getX(),block.getY(),block.getZ());if(level.isRainingAt(at.above()))return true;
        for(int x=-4;x<=4;x++)for(int z=-4;z<=4;z++)for(int y=0;y<=1;y++){
            var near=at.offset(x,y,z);if(block.getWorld().isChunkLoaded(near.getX()>>4,near.getZ()>>4)&&level.getFluidState(near).is(FluidTags.WATER))return true;
        }return false;
    }
    private void moisture(Block block,int value){
        var next=block.getState();var data=(Farmland)block.getBlockData();data.setMoisture(value);next.setBlockData(data);var event=new MoistureChangeEvent(block,next);
        changingMoisture=true;try{Bukkit.getPluginManager().callEvent(event);}finally{changingMoisture=false;}
        if(!event.isCancelled()&&farmland(block)&&block.getType()==Material.FARMLAND){event.getNewState().update(false,false);render(block);}
    }
    private void boost(Block block,RandomSource random){
        if(random.nextFloat()>boostChance)return;var above=block.getRelative(BlockFace.UP);
        if(!listed(rules.getAsJsonArray("planted_from_below"),above)&&grow(above))return;
        var below=block.getRelative(BlockFace.DOWN);if(listed(rules.getAsJsonArray("planted_from_below"),below))grow(below);
    }
    boolean grow(Block block){
        if(listed(rules.getAsJsonArray("unaffected_by_rich_soil"),block))return false;
        if(tomatoes.crop(block)!=null)return tomatoes.boost(block);
        for(var entity:block.getWorld().getNearbyEntities(block.getLocation().add(.5,0,.5),.45,.15,.45))if(entity instanceof ItemDisplay&&entity.getScoreboardTags().contains("cnk.crop")){
            var scoreboard=Bukkit.getScoreboardManager().getMainScoreboard();var age=scoreboard.getObjective("cnk.age");var max=scoreboard.getObjective("cnk.max_age");String entry=entity.getUniqueId().toString();
            if(age==null||max==null||age.getScore(entry).getScore()>=max.getScore(entry).getScore())return false;
            QuietCommands.run("execute as "+entity.getUniqueId()+" at @s run function farmstead_feast:soil/boost_crop");return true;
        }
        if(colonies.isColony(block))return false;
        if(wild.isWild(block))return wild.boost(block,true);
        var level=((CraftWorld)block.getWorld()).getHandle();var pos=new BlockPos(block.getX(),block.getY(),block.getZ());var state=level.getBlockState(pos);
        if(state.getBlock() instanceof BonemealableBlock plant&&plant.isValidBonemealTarget(level,pos,state,BonemealSource.INTERACTION)){
            plant.performBonemeal(level,level.getRandom(),pos,state,BonemealSource.INTERACTION);block.getWorld().spawnParticle(Particle.HAPPY_VILLAGER,block.getLocation().add(.5,.5,.5),5,.3,.3,.3);return true;
        }return false;
    }
    void render(Block block){
        var display=blocks.display(block);if(display==null||!soil(block))return;String kind=blocks.kind(block);String stateKey="";
        if("organic_compost".equals(kind)){prepareComparator(block,stage(display));stateKey="composting="+stage(display);}
        else if(farmland(block)&&block.getBlockData() instanceof Farmland data)stateKey="moisture="+data.getMoisture();
        var definition=states.getAsJsonObject(kind).getAsJsonObject("variants");var row=definition.get(stateKey);if(row==null)return;
        var variant=(row.isJsonArray()?row.getAsJsonArray().get(0):row).getAsJsonObject();String model=variant.get("model").getAsString();
        var item=display.getItemStack();if(!model.equals(Objects.toString(item.getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL),""))){item.setData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL,net.kyori.adventure.key.Key.key(model));display.setItemStack(item);}
    }
    private static boolean marker(ItemStack stack){return stack!=null&&!stack.isEmpty()&&stack.getPersistentDataContainer().has(MARKER,PersistentDataType.BYTE);}
    static void clearBacking(Block block,boolean dropOthers){
        if(!(block.getState() instanceof Barrel barrel))return;var inventory=barrel.getInventory();
        var level=((CraftWorld)block.getWorld()).getHandle();var pos=new BlockPos(block.getX(),block.getY(),block.getZ());
        if(level.getPoiManager().getType(pos).isEmpty())net.minecraft.world.entity.ai.village.poi.PoiTypes.forState(level.getBlockState(pos)).ifPresent(type->level.getPoiManager().add(pos,type));
        for(int i=0;i<inventory.getSize();i++){var item=inventory.getItem(i);if(item==null)continue;if(marker(item))inventory.setItem(i,null);else if(dropOthers){inventory.setItem(i,null);block.getWorld().dropItemNaturally(block.getLocation().add(.5,.5,.5),item);}}
    }
    private void prepareComparator(Block block,int stage){
        if(!(block.getState() instanceof Barrel barrel))return;
        var manager=((CraftWorld)block.getWorld()).getHandle().getPoiManager();var pos=new BlockPos(block.getX(),block.getY(),block.getZ());if(manager.getType(pos).isPresent())manager.remove(pos);
        if(barrel.getPersistentDataContainer().getOrDefault(preparedKey,PersistentDataType.INTEGER,-1)==stage)return;
        var inventory=barrel.getInventory();for(var item:inventory.getContents())if(item!=null&&!item.isEmpty()&&!marker(item)){plugin.getLogger().warning("Preserving unexpected compost backing contents at "+block.getLocation());return;}
        barrel.getPersistentDataContainer().set(preparedKey,PersistentDataType.INTEGER,stage);barrel.update(false,false);int units=(7-stage)*27*64/14+1;
        inventory=((Barrel)block.getState()).getInventory();for(int slot=0;slot<27;slot++){int count=Math.min(64,units);units-=count;if(count==0)inventory.setItem(slot,null);else{var item=new ItemStack(Material.BARRIER,count);item.editPersistentDataContainer(data->data.set(MARKER,PersistentDataType.BYTE,(byte)1));inventory.setItem(slot,item);}}
        block.getState().update(false,true);
    }
    private boolean ownedInventory(Inventory inventory){var location=inventory.getLocation();return location!=null&&compost(location.getBlock());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent e){if(soil(e.getBlockPlaced())){
        var block=e.getBlockPlaced();if("rich_soil".equals(blocks.kind(block))&&block.getType()==Material.FARMLAND)blocks.transition(block,"rich_soil_farmland");
        else if(farmland(block)&&block.getType()==Material.DIRT)blocks.transition(block,"rich_soil");
        dirty=true;render(block);if(compost(block)&&e.canBuild()){var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_organic_compost"));if(advancement!=null)e.getPlayer().getAdvancementProgress(advancement).awardCriteria("place_organic_compost");}
        Bukkit.getScheduler().runTask(plugin,()->{if(soil(block))render(block);});
    }}
    @EventHandler public void loaded(EntitiesLoadEvent e){dirty=true;}
    @EventHandler public void unloaded(EntitiesUnloadEvent e){dirty=true;}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void moisture(MoistureChangeEvent e){if(farmland(e.getBlock())&&!changingMoisture)e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void fade(BlockFadeEvent e){if(!farmland(e.getBlock()))return;var above=e.getBlock().getRelative(BlockFace.UP);if(!above.getType().isSolid()||above.getType()==Material.MELON||above.getType()==Material.PUMPKIN)e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void changed(EntityChangeBlockEvent e){if((farmland(e.getBlock())&&e.getTo()==Material.DIRT)||(soil(e.getBlock())&&e.getEntity() instanceof Enderman)||("rich_soil".equals(blocks.kind(e.getBlock()))&&e.getTo()==Material.DIRT_PATH))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void spread(BlockSpreadEvent e){if(soil(e.getBlock()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void tree(StructureGrowEvent e){
        e.getBlocks().removeIf(state->"rich_soil".equals(blocks.kind(state.getBlock()))&&(state.getType()==Material.DIRT||state.getType()==Material.PODZOL));
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void interact(PlayerInteractEvent e){
        var block=e.getClickedBlock();if(block==null||e.getAction()!=Action.RIGHT_CLICK_BLOCK)return;
        if(compost(block))e.setUseInteractedBlock(Event.Result.DENY);
        if("rich_soil".equals(blocks.kind(block))&&e.getItem()!=null){
            if(Tag.ITEMS_SHOVELS.isTagged(e.getItem().getType())||(Tag.ITEMS_HOES.isTagged(e.getItem().getType())&&!block.getRelative(BlockFace.UP).isEmpty()))e.setUseItemInHand(Event.Result.DENY);
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void opened(InventoryOpenEvent e){if(ownedInventory(e.getInventory()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void moved(InventoryMoveItemEvent e){if(ownedInventory(e.getSource())||ownedInventory(e.getDestination()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){if(compost(e.getBlock()))clearBacking(e.getBlock(),false);dirty=true;}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void dropped(BlockDropItemEvent e){for(var item:e.getItems())if(marker(item.getItemStack()))item.remove();}
}
