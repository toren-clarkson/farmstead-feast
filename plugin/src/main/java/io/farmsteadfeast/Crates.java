package io.farmsteadfeast;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.player.*;
import org.bukkit.event.world.*;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.joml.Vector3f;
import org.joml.Quaternionf;
import java.util.*;

/** Persistent full-cube custom blocks; the display owns their identity and state. */
final class Crates implements Listener {
    private final FarmsteadFeast plugin;
    private final NamespacedKey kindKey,faceKey,pairedKey;
    private final JsonObject tatamiVariants,riceVariants;
    private final Set<String> names=new HashSet<>();
    private record Position(UUID world,int x,int y,int z) {}
    private final Map<Position,ItemDisplay> loaded=new HashMap<>();
    private final Map<UUID,String> kinds=new HashMap<>();
    private int clock;
    private record PlacementFace(Block target,BlockFace face) {}
    private final Map<UUID,PlacementFace> clicked=new HashMap<>();
    Crates(FarmsteadFeast plugin,JsonArray definitions,JsonObject tatamiVariants,JsonObject riceVariants){
        this.plugin=plugin;kindKey=new NamespacedKey(plugin,"crate_kind");faceKey=new NamespacedKey(plugin,"tatami_face");pairedKey=new NamespacedKey(plugin,"tatami_paired");this.tatamiVariants=tatamiVariants;
        this.riceVariants=riceVariants;for(var value:definitions)names.add(value.getAsString());
    }
    private Position pos(Block b){return new Position(b.getWorld().getUID(),b.getX(),b.getY(),b.getZ());}
    String kind(Block block){var display=loaded.get(pos(block));return display==null?null:kinds.computeIfAbsent(display.getUniqueId(),id->display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING));}
    ItemDisplay display(Block block){return loaded.get(pos(block));}
    List<ItemDisplay> anchors(){return List.copyOf(loaded.values());}
    List<ItemDisplay> anchors(Set<String> names){return loaded.values().stream().filter(d->names.contains(kinds.get(d.getUniqueId()))).toList();}
    private Material carrier(ItemDisplay display){String name=display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING);return "rope".equals(name)&&display.getLocation().getBlock().getType()==Material.LADDER?Material.LADDER:carrier(name);}
    private Material carrier(String name){return switch(name){case "rope"->Material.VINE;case "rope_fence"->Material.OAK_FENCE;case "rope_fence_gate"->Material.OAK_FENCE_GATE;case "safety_net"->Material.STONE_SLAB;case "wooden_basket","bamboo_basket"->Material.CHEST;case "canvas_rug","full_tatami_mat","half_tatami_mat"->Material.WHITE_CARPET;case "rice_bag","tatami"->Material.WHITE_WOOL;case "straw_bale","rice_bale"->Material.HAY_BLOCK;case "organic_compost"->Material.BARREL;case "rich_soil"->Material.DIRT;case "rich_soil_farmland"->Material.FARMLAND;case "propelplant_cane","chorus_succulent","gearo_berry"->Material.BROWN_MUSHROOM;case "brown_mushroom_colony"->Material.BROWN_MUSHROOM;case "red_mushroom_colony"->Material.RED_MUSHROOM;case "wild_rice"->Material.SMALL_DRIPLEAF;case "sandy_shrub"->Material.DEAD_BUSH;case "mature_dandelion","wild_bellpeppers","wild_broccoli","wild_cauliflowers","wild_garlic","wild_sweet_potatoes","wild_turnips","wild_zucchinis","wild_cucumbers","wild_ghost_peppers","wild_oats","wild_peanuts","wild_cabbages","wild_onions","wild_tomatoes","wild_carrots","wild_potatoes","wild_beetroots"->Material.POPPY;default->Material.OAK_PLANKS;};}
    private boolean plant(String name){return Ropes.NAMES.contains(name)||Baskets.NAMES.contains(name)||name.endsWith("_mushroom_colony")||name.startsWith("wild_")||name.equals("mature_dandelion")||name.equals("sandy_shrub")||name.equals("chorus_succulent")||name.equals("propelplant_cane")||name.equals("gearo_berry");}
    private boolean tatami(ItemDisplay display){return display!=null&&display.isValid()&&"tatami".equals(display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING));}
    private BlockFace facing(ItemDisplay display){return BlockFace.valueOf(display.getPersistentDataContainer().getOrDefault(faceKey,PersistentDataType.STRING,"DOWN"));}
    private boolean paired(ItemDisplay display){return display.getPersistentDataContainer().getOrDefault(pairedKey,PersistentDataType.BYTE,(byte)0)==1;}
    ItemStack original(ItemDisplay display){
        var item=display.getItemStack().asOne();item.setData(DataComponentTypes.ITEM_MODEL,Key.key("farmstead_feast:"+display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING)));return item;
    }
    private ItemStack identity(ItemStack original,String name){
        var old=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(original);
        var target=org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(plugin.item("farmstead_feast:"+name));
        var data=old.getOrDefault(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.EMPTY).copyTag();
        data.merge(target.getOrDefault(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.EMPTY).copyTag());
        var custom=old.get(net.minecraft.core.component.DataComponents.CUSTOM_NAME);var lore=old.get(net.minecraft.core.component.DataComponents.LORE);
        old.applyComponentsAndValidate(target.getComponentsPatch());if(custom!=null)old.set(net.minecraft.core.component.DataComponents.CUSTOM_NAME,custom);if(lore!=null)old.set(net.minecraft.core.component.DataComponents.LORE,lore);
        old.set(net.minecraft.core.component.DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.of(data));return org.bukkit.craftbukkit.inventory.CraftItemStack.asBukkitCopy(old.copyWithCount(1));
    }
    void transition(Block block,String name){
        var display=display(block);if(display==null||!names.contains(name))throw new IllegalArgumentException("Missing owned block transition at "+pos(block));
        if("organic_compost".equals(kind(block)))Soils.clearBacking(block,true);
        var item=identity(original(display),name);if(block.getType()!=carrier(name))block.setType(carrier(name),false);
        display.getPersistentDataContainer().set(kindKey,PersistentDataType.STRING,name);display.setItemStack(item);
        kinds.put(display.getUniqueId(),name);
    }
    private ItemStack dropped(ItemDisplay display){var item=original(display);return "rich_soil_farmland".equals(display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING))?identity(item,"rich_soil"):item;}
    private void track(Entity entity){
        if(!(entity instanceof ItemDisplay display)||!names.contains(display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING)))return;
        kinds.put(display.getUniqueId(),display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING));
        if(plant(kinds.get(display.getUniqueId()))&&display.getTransformation().getTranslation().y==.5f){
            var at=display.getLocation().getBlock();((org.bukkit.craftbukkit.entity.CraftEntity)display).getHandle().setPos(at.getX()+.5,at.getY()+.5,at.getZ()+.5);
            var transform=display.getTransformation();transform.getTranslation().zero();display.setTransformation(transform);
        }
        if(plant(display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING))){display.addScoreboardTag("farmstead_feast.hidden_plant");plugin.hidePlant(display);}
        var previous=loaded.putIfAbsent(pos(display.getLocation().getBlock()),display);
        if(previous!=null&&!previous.getUniqueId().equals(display.getUniqueId()))display.remove();
    }
    void start(){for(var world:Bukkit.getWorlds())for(var display:world.getEntitiesByClass(ItemDisplay.class))track(display);Bukkit.getScheduler().runTaskTimer(plugin,this::tick,1,5);}
    void close(){loaded.clear();kinds.clear();clicked.clear();}
    void forget(Block b){var display=loaded.remove(pos(b));if(tatami(display))for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
        var neighbor=loaded.get(pos(b.getRelative(face)));if(tatami(neighbor)&&facing(neighbor)==face.getOppositeFace())neighbor.getPersistentDataContainer().set(pairedKey,PersistentDataType.BYTE,(byte)0);
    }if(display!=null){kinds.remove(display.getUniqueId());for(var passenger:display.getPassengers())passenger.remove();display.remove();}}
    private void tick(){clock++;for(var display:List.copyOf(loaded.values())){
        var block=display.getLocation().getBlock();if(!block.getWorld().isChunkLoaded(block.getX()>>4,block.getZ()>>4))continue;
        if("rich_soil".equals(kind(block))&&block.getType()==Material.FARMLAND)transition(block,"rich_soil_farmland");
        else if("rich_soil_farmland".equals(kind(block))&&block.getType()==Material.DIRT)transition(block,"rich_soil");
        if(!display.isValid()||(block.getType()!=carrier(display)&&block.getType()!=Material.MOVING_PISTON)){forget(block);continue;}
        String kind=display.getPersistentDataContainer().get(kindKey,PersistentDataType.STRING);
        if("straw_bale".equals(kind)&&block.getType()==Material.HAY_BLOCK){
            var axis=((org.bukkit.block.data.Orientable)block.getBlockData()).getAxis();var model=Key.key("farmstead_feast:straw_bale"+(axis==Axis.Y?"":"_horizontal"));
            var shown=display.getItemStack();if(!model.equals(shown.getData(DataComponentTypes.ITEM_MODEL))){shown.setData(DataComponentTypes.ITEM_MODEL,model);display.setItemStack(shown);}
            display.setRotation(axis==Axis.X?-90:0,axis==Axis.Y?0:90);
        }
        JsonObject variant="rice_bale".equals(kind)?riceVariants.getAsJsonObject("facing="+facing(display).name().toLowerCase(java.util.Locale.ROOT)):null;
        if(tatami(display)){
            var face=facing(display);var neighbor=block.getRelative(face);
            if(paired(display)&&neighbor.getWorld().isChunkLoaded(neighbor.getX()>>4,neighbor.getZ()>>4)&&neighbor.getChunk().isEntitiesLoaded()&&neighbor.getType()!=Material.MOVING_PISTON&&(!tatami(loaded.get(pos(neighbor)))||neighbor.getType()!=Material.WHITE_WOOL))display.getPersistentDataContainer().set(pairedKey,PersistentDataType.BYTE,(byte)0);
            variant=tatamiVariants.getAsJsonObject("facing="+face.name().toLowerCase(java.util.Locale.ROOT)+",paired="+paired(display));
        }
        if(variant!=null){
            var model=Key.key(variant.get("model").getAsString().replace("farmersdelight:block/","farmstead_feast:"));var shown=display.getItemStack();
            if(!model.equals(shown.getData(DataComponentTypes.ITEM_MODEL))){shown.setData(DataComponentTypes.ITEM_MODEL,model);display.setItemStack(shown);}
            float pitch=variant.has("x")?variant.get("x").getAsFloat():0;
            // Entity pitch clamps at 90 degrees; flip downward models in the display transform.
            var rotation=new Quaternionf().rotationX(pitch==180?(float)Math.PI:0);var transform=display.getTransformation();
            if(!transform.getLeftRotation().equals(rotation)){transform.getLeftRotation().set(rotation);display.setTransformation(transform);}
            display.setRotation(180+(variant.has("y")?variant.get("y").getAsFloat():0),pitch==180?0:pitch);
        }
        if(clock%4!=0&&display.getBrightness()!=null)continue;
        int blockLight=0,skyLight=0;
        for(var face:List.of(BlockFace.UP,BlockFace.DOWN,BlockFace.NORTH,BlockFace.SOUTH,BlockFace.EAST,BlockFace.WEST)){
            var outside=block.getRelative(face);if(outside.getY()<block.getWorld().getMinHeight()||outside.getY()>=block.getWorld().getMaxHeight())continue;
            blockLight=Math.max(blockLight,outside.getLightFromBlocks());skyLight=Math.max(skyLight,outside.getLightFromSky());
        }
        var brightness=new Display.Brightness(blockLight,skyLight);if(!brightness.equals(display.getBrightness()))display.setBrightness(brightness);
        for(var passenger:display.getPassengers())if(passenger instanceof ItemDisplay child&&!brightness.equals(child.getBrightness()))child.setBrightness(brightness);
    }}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void face(PlayerInteractEvent e){
        if(e.getAction()!=Action.RIGHT_CLICK_BLOCK||e.useItemInHand()==Event.Result.DENY||(!plugin.isItem(e.getItem(),"farmstead_feast:straw_bale")&&!plugin.isItem(e.getItem(),"farmstead_feast:tatami")))return;
        var block=e.getClickedBlock();var point=e.getClickedPosition();
        var hit=point==null?new net.minecraft.world.phys.Vec3(block.getX()+.5,block.getY()+.5,block.getZ()+.5):new net.minecraft.world.phys.Vec3(block.getX()+point.getX(),block.getY()+point.getY(),block.getZ()+point.getZ());
        var context=new net.minecraft.world.item.context.BlockPlaceContext(((org.bukkit.craftbukkit.entity.CraftPlayer)e.getPlayer()).getHandle(),e.getHand()==org.bukkit.inventory.EquipmentSlot.HAND?net.minecraft.world.InteractionHand.MAIN_HAND:net.minecraft.world.InteractionHand.OFF_HAND,
            org.bukkit.craftbukkit.inventory.CraftItemStack.asNMSCopy(e.getItem()),new net.minecraft.world.phys.BlockHitResult(hit,net.minecraft.core.Direction.valueOf(e.getBlockFace().name()),new net.minecraft.core.BlockPos(block.getX(),block.getY(),block.getZ()),false));
        var target=context.getClickedPos();clicked.put(e.getPlayer().getUniqueId(),new PlacementFace(block.getWorld().getBlockAt(target.getX(),target.getY(),target.getZ()),e.getBlockFace()));
    }
    @EventHandler public void quit(PlayerQuitEvent e){clicked.remove(e.getPlayer().getUniqueId());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void placed(BlockPlaceEvent e){
        if(!e.canBuild()||Baskets.NAMES.stream().anyMatch(name->plugin.isItem(e.getItemInHand(),"farmstead_feast:"+name))||Mats.NAMES.stream().anyMatch(name->plugin.isItem(e.getItemInHand(),"farmstead_feast:"+name)))return;
        var block=e.getBlockPlaced();var hit=clicked.remove(e.getPlayer().getUniqueId());
        // Paper also emits placement events for hoe/state changes, not just replacement blocks.
        var owned=display(block);var previousKind=kind(block);
        if(("rich_soil".equals(previousKind)&&block.getType()==Material.FARMLAND)||("rich_soil_farmland".equals(previousKind)&&block.getType()==Material.DIRT))return;
        if(owned!=null&&block.getType()==carrier(owned)&&e.getBlockReplacedState().getType()==block.getType())return;
        if(block.getType()!=Material.CHISELED_BOOKSHELF&&block.getType()!=Material.SEA_PICKLE){forget(block);return;}
        for(String name:names)if(plugin.isItem(e.getItemInHand(),"farmstead_feast:"+name)){
            var face=hit!=null&&hit.target().equals(block)?hit.face():e.getBlockAgainst().getFace(block);
            create(block,name,e.getItemInHand(),face==null?BlockFace.UP:face,e.getPlayer().isSneaking());return;
        }
        forget(block);
    }
    ItemDisplay create(Block block,String name,ItemStack item,BlockFace face,boolean separate){
        if(!names.contains(name))throw new IllegalArgumentException("Unknown owned block: "+name);
        forget(block);block.setType(carrier(name),false);
        if(name.equals("straw_bale")||name.equals("rice_bale")){
            var data=(org.bukkit.block.data.Orientable)block.getBlockData();
            data.setAxis(face==BlockFace.EAST||face==BlockFace.WEST?Axis.X:face==BlockFace.NORTH||face==BlockFace.SOUTH?Axis.Z:Axis.Y);block.setBlockData(data,false);
        }
        boolean plant=plant(name);
        var display=block.getWorld().spawn(block.getLocation().add(.5,.5,.5),ItemDisplay.class);
        configure(display,name,item);
        if(name.equals("rice_bale"))display.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,face.name());
        if(name.equals("tatami")){
            face=face.getOppositeFace();display.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,face.name());
            var neighbor=loaded.get(pos(block.getRelative(face)));
            if(!separate&&tatami(neighbor)&&!paired(neighbor)&&block.getRelative(face).getType()==Material.WHITE_WOOL){
                display.getPersistentDataContainer().set(pairedKey,PersistentDataType.BYTE,(byte)1);neighbor.getPersistentDataContainer().set(pairedKey,PersistentDataType.BYTE,(byte)1);neighbor.getPersistentDataContainer().set(faceKey,PersistentDataType.STRING,face.getOppositeFace().name());
            }
        }
        track(display);tick();return display;
    }
    void configure(ItemDisplay display,String name,ItemStack item){
        display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);display.setItemStack(item.asOne());
        var transform=display.getTransformation();transform.getScale().set(new Vector3f(1.002f));transform.getTranslation().zero();if(plant(name))display.addScoreboardTag("farmstead_feast.hidden_plant");display.setTransformation(transform);
        display.getPersistentDataContainer().set(kindKey,PersistentDataType.STRING,name);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void drops(BlockDropItemEvent e){
        var display=loaded.get(pos(e.getBlock()));if(display==null||e.getBlockState().getType()!=carrier(display))return;
        if(kind(e.getBlock())!=null&&(plant(kind(e.getBlock()))||Mats.NAMES.contains(kind(e.getBlock()))))return;
        Material nativeDrop=carrier(display)==Material.FARMLAND?Material.DIRT:carrier(display);
        for(var item:e.getItems())if(item.getItemStack().getType()==nativeDrop){item.setItemStack(dropped(display));break;}
        forget(e.getBlock());
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){
        var expected=loaded.get(pos(e.getBlock()));if(expected==null)return;
        Bukkit.getScheduler().runTask(plugin,()->{if(loaded.get(pos(e.getBlock()))==expected&&e.getBlock().getType()!=carrier(expected))forget(e.getBlock());});
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void burn(BlockBurnEvent e){var display=loaded.get(pos(e.getBlock()));if(display!=null&&carrier(display)!=Material.HAY_BLOCK&&!kind(e.getBlock()).startsWith("wild_"))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList(),e.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(BlockExplodeEvent e){explosion(e.blockList(),e.getYield());}
    private void explosion(List<Block> blocks,float yield){
        for(var iterator=blocks.iterator();iterator.hasNext();){var block=iterator.next();var display=loaded.get(pos(block));if(display==null)continue;
            if(kind(block)!=null&&(plant(kind(block))||Mats.NAMES.contains(kind(block))))continue;
            var item=dropped(display);if("organic_compost".equals(kind(block)))Soils.clearBacking(block,true);iterator.remove();forget(block);block.setType(Material.AIR,false);
            if(Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS))&&Math.random()<yield)block.getWorld().dropItemNaturally(block.getLocation(),item);
        }
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void extend(BlockPistonExtendEvent e){move(e.getBlocks(),e.getDirection());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void retract(BlockPistonRetractEvent e){move(e.getBlocks(),e.getDirection());}
    private void move(List<Block> blocks,BlockFace direction){
        Map<ItemDisplay,Location> moving=new LinkedHashMap<>();
        for(var block:blocks){
            if("safety_net".equals(kind(block))||block.getPistonMoveReaction()==org.bukkit.block.PistonMoveReaction.BREAK||Mats.NAMES.contains(Objects.toString(kind(block),"")))continue;
            var display=loaded.remove(pos(block));if(display!=null)moving.put(display,display.getLocation().add(direction.getModX(),direction.getModY(),direction.getModZ()));
        }
        for(var entry:moving.entrySet()){
            // Internal render anchors follow native block movement, not player teleports.
            ((org.bukkit.craftbukkit.entity.CraftEntity)entry.getKey()).getHandle().setPos(entry.getValue().getX(),entry.getValue().getY(),entry.getValue().getZ());
            loaded.put(pos(entry.getValue().getBlock()),entry.getKey());
        }
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent e){
        var display=loaded.get(pos(e.getBlock()));if(display==null)return;
        if(plant(kind(e.getBlock()))||Mats.NAMES.contains(kind(e.getBlock())))return;
        e.setCancelled(true);pickItem(e.getPlayer(),original(display),e.getTargetSlot());
    }
    static void pickItem(Player player,ItemStack item,int slot){
        var inventory=player.getInventory();
        for(int i=0;i<36;i++)if(item.isSimilar(inventory.getItem(i))){
            if(i<9)inventory.setHeldItemSlot(i);
            else{var old=inventory.getItem(slot);inventory.setItem(slot,inventory.getItem(i));inventory.setItem(i,old);inventory.setHeldItemSlot(slot);}return;
        }
        if(player.getGameMode()==GameMode.CREATIVE){inventory.setItem(slot,item);inventory.setHeldItemSlot(slot);}
    }
    @EventHandler public void loaded(EntitiesLoadEvent e){for(var entity:e.getEntities())track(entity);}
    @EventHandler public void added(com.destroystokyo.paper.event.entity.EntityAddToWorldEvent e){if(e.getEntity() instanceof ItemDisplay&&e.getEntity().getPersistentDataContainer().has(kindKey,PersistentDataType.STRING))Bukkit.getScheduler().runTask(plugin,()->{if(e.getEntity().isValid())track(e.getEntity());});}
    @EventHandler public void removed(com.destroystokyo.paper.event.entity.EntityRemoveFromWorldEvent e){if(e.getEntity() instanceof ItemDisplay display){loaded.remove(pos(display.getLocation().getBlock()),display);kinds.remove(display.getUniqueId());}}
    @EventHandler(priority=EventPriority.MONITOR) public void unloaded(EntitiesUnloadEvent e){for(var entity:e.getEntities())if(entity instanceof ItemDisplay display){loaded.remove(pos(display.getLocation().getBlock()),display);kinds.remove(display.getUniqueId());}}
}
