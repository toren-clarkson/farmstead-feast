package io.farmsteadfeast;

import com.google.gson.JsonObject;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.parameters.*;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.Bisected;
import org.bukkit.block.data.Waterlogged;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import java.util.*;

/** Source wild plants, paired waterlogged rice and native tool-aware loot. */
final class WildPlants implements Listener {
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final JsonObject states;
    private final Set<UUID> removing=new HashSet<>();
    WildPlants(FarmsteadFeast plugin,Crates blocks,JsonObject spec){this.plugin=plugin;this.blocks=blocks;states=spec.getAsJsonObject("states");}
    boolean isWild(Block block){return states.has(Objects.toString(blocks.kind(block),""));}
    Block root(Block block){if(isWild(block))return block;var below=block.getRelative(BlockFace.DOWN);return "wild_rice".equals(blocks.kind(below))?below:null;}
    private boolean rice(Block block){return "wild_rice".equals(blocks.kind(block));}
    boolean propel(Block block){return "propelplant_cane".equals(blocks.kind(block));}
    private final NamespacedKey pearlKey=new NamespacedKey("farmstead_feast","propel_pearl");
    private boolean pearl(Block block){return propel(block)&&blocks.display(block).getPersistentDataContainer().getOrDefault(pearlKey,org.bukkit.persistence.PersistentDataType.BYTE,(byte)0)==1;}
    private void pearl(Block block,boolean value){blocks.display(block).getPersistentDataContainer().set(pearlKey,org.bukkit.persistence.PersistentDataType.BYTE,(byte)(value?1:0));render(block);}
    private boolean floor(Block block,String name){if(name.equals("propelplant_cane")){var below=block.getRelative(BlockFace.DOWN);return Tag.NYLIUM.isTagged(below.getType())||below.getType()==Material.NETHERRACK||propel(below)&&!pearl(below);}var below=block.getRelative(BlockFace.DOWN);String own=blocks.kind(below);if(name.equals("mature_dandelion"))return Tag.DIRT.isTagged(below.getType())||below.getType()==Material.FARMLAND;if(name.equals("wild_ghost_peppers"))return Tag.DIRT.isTagged(below.getType())||Tag.NYLIUM.isTagged(below.getType());return Tag.SAND.isTagged(below.getType())||(!name.equals("sandy_shrub")&&(Tag.DIRT.isTagged(below.getType())||"rich_soil".equals(own)));}
    boolean canPlace(Block block,String name){
        if(!floor(block,name))return false;
        if(name.equals("wild_rice"))return block.getY()+1<block.getWorld().getMaxHeight()&&block.getType()==Material.WATER&&block.getBlockData() instanceof org.bukkit.block.data.Levelled data&&data.getLevel()==0&&block.getRelative(BlockFace.UP).isEmpty();
        return block.isEmpty();
    }
    boolean survives(Block block){
        if(!isWild(block)||!floor(block,blocks.kind(block)))return false;
        if(!rice(block))return true;
        return block.getType()==Material.SMALL_DRIPLEAF&&block.getBlockData() instanceof Waterlogged data&&data.isWaterlogged()&&block.getRelative(BlockFace.UP).getBlockData() instanceof org.bukkit.block.data.type.SmallDripleaf upper&&upper.getHalf()==Bisected.Half.TOP;
    }
    ItemDisplay place(Block block,String name,ItemStack item){
        var display=blocks.create(block,name,item,BlockFace.UP,false);
        if(name.equals("wild_rice")){
            var bottom=(org.bukkit.block.data.type.SmallDripleaf)Material.SMALL_DRIPLEAF.createBlockData();bottom.setHalf(Bisected.Half.BOTTOM);bottom.setWaterlogged(true);block.setBlockData(bottom,false);
            var upper=(org.bukkit.block.data.type.SmallDripleaf)bottom.clone();upper.setHalf(Bisected.Half.TOP);upper.setWaterlogged(false);block.getRelative(BlockFace.UP).setBlockData(upper,false);
        }render(block);return display;
    }
    void start(){for(var display:blocks.anchors())if(isWild(display.getLocation().getBlock()))render(display.getLocation().getBlock());Bukkit.getScheduler().runTaskTimer(plugin,()->{for(var display:blocks.anchors())if(isWild(display.getLocation().getBlock()))render(display.getLocation().getBlock());},20,20);}
    @EventHandler public void loaded(org.bukkit.event.world.EntitiesLoadEvent e){for(var entity:e.getEntities())if(entity instanceof ItemDisplay&&isWild(entity.getLocation().getBlock()))render(entity.getLocation().getBlock());}
    void render(Block block){
        if(!isWild(block))return;var display=blocks.display(block);String name=blocks.kind(block);boolean rice=rice(block);
        var variants=states.getAsJsonObject(name).getAsJsonObject("variants");String model=variants.getAsJsonObject(propel(block)?"stem="+!propel(block.getRelative(BlockFace.DOWN))+",pearl="+pearl(block)+",bud="+!propel(block.getRelative(BlockFace.UP)):rice?"half=lower":"").get("model").getAsString();
        var shown=display.getItemStack();var key=Key.key(model);if(!key.equals(shown.getData(DataComponentTypes.ITEM_MODEL))){shown.setData(DataComponentTypes.ITEM_MODEL,key);display.setItemStack(shown);}
        if(!rice){var pos=new BlockPos(block.getX(),block.getY(),block.getZ());var state=((CraftWorld)block.getWorld()).getHandle().getBlockState(pos);var offset=state.getOffset(pos);var transform=display.getTransformation();transform.getTranslation().x=(float)offset.x;transform.getTranslation().z=(float)offset.z;display.setTransformation(transform);}
        Interaction hit=null;ItemDisplay upper=null;for(var passenger:display.getPassengers()){if(passenger instanceof Interaction interaction)hit=interaction;else if(passenger instanceof ItemDisplay item)upper=item;}
        if(hit==null){hit=block.getWorld().spawn(display.getLocation(),Interaction.class);hit.addScoreboardTag("farmstead_feast.wild_plant_interaction");hit.setResponsive(true);display.addPassenger(hit);}
        hit.setInteractionWidth(.75f);hit.setInteractionHeight(rice?2:propel(block)?1:.8125f);
        if(rice&&upper==null){upper=block.getWorld().spawn(display.getLocation(),ItemDisplay.class);upper.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);var item=blocks.original(display);item.setData(DataComponentTypes.ITEM_MODEL,Key.key(variants.getAsJsonObject("half=upper").get("model").getAsString()));upper.setItemStack(item);var transform=upper.getTransformation();transform.getTranslation().y=1f;upper.setTransformation(transform);display.addPassenger(upper);}
        plugin.hidePlant(display);
    }
    List<ItemStack> loot(Block block,ItemStack tool,Player player,Float explosion){
        if(!isWild(block)||(rice(block)&&!survives(block))||(explosion!=null&&explosion<=0))return List.of();
        if(propel(block)){var items=new ArrayList<ItemStack>();items.add(blocks.original(blocks.display(block)));if(pearl(block))items.add(plugin.item("farmstead_feast:propelpearl"));return items;}
        var level=((CraftWorld)block.getWorld()).getHandle();var pos=new BlockPos(block.getX(),block.getY(),block.getZ());
        var params=new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN,net.minecraft.world.phys.Vec3.atCenterOf(pos)).withParameter(LootContextParams.BLOCK_STATE,level.getBlockState(pos)).withParameter(LootContextParams.TOOL,CraftItemStack.asNMSCopy(tool));
        if(player!=null)params.withParameter(LootContextParams.THIS_ENTITY,((CraftPlayer)player).getHandle());
        if(explosion!=null)params.withParameter(LootContextParams.EXPLOSION_RADIUS,1/explosion);
        var id=ResourceKey.create(Registries.LOOT_TABLE,Identifier.parse("farmstead_feast:wild_plants/"+blocks.kind(block)));
        return level.getServer().reloadableRegistries().getLootTable(id).getRandomItems(params.create(LootContextParamSets.BLOCK)).stream().map(stack->{var item=CraftItemStack.asBukkitCopy(stack);return plugin.isItem(item,"farmstead_feast:"+blocks.kind(block))?blocks.original(blocks.display(block)).asQuantity(item.getAmount()):item;}).toList();
    }
    private void drop(Block block,List<ItemStack> items){if(Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS)))for(var item:items)block.getWorld().dropItemNaturally(block.getLocation().add(.5,.3,.5),item);}
    private void remove(Block block,Block clicked){
        var display=blocks.display(block);if(display==null)return;boolean rice=rice(block);removing.add(display.getUniqueId());
        try{if(propel(block)){var above=block.getRelative(BlockFace.UP);if(propel(above)){drop(above,loot(above,new ItemStack(Material.AIR),null,null));remove(above,null);}}if(rice){var upper=block.getRelative(BlockFace.UP);if(!upper.equals(clicked)&&upper.getType()==Material.SMALL_DRIPLEAF)upper.setType(Material.AIR,false);if(!block.equals(clicked)&&block.getType()==Material.SMALL_DRIPLEAF)block.setType(Material.WATER,false);}else if(!block.equals(clicked))block.setType(Material.AIR,false);blocks.forget(block);}finally{removing.remove(display.getUniqueId());}
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){var block=root(e.getBlock());if(block==null)return;e.setDropItems(false);if(e.getPlayer().getGameMode()!=GameMode.CREATIVE)drop(block,loot(block,e.getPlayer().getInventory().getItemInMainHand(),e.getPlayer(),null));remove(block,e.getBlock());}
    @EventHandler(priority=EventPriority.HIGHEST) public void build(BlockCanBuildEvent e){
        if(e.getPlayer()==null)return;var held=e.getPlayer().getInventory().getItem(e.getHand());for(String name:states.keySet())if(plugin.isItem(held,"farmstead_feast:"+name)){
            var existing=e.getBlock();boolean valid=floor(existing,name);
            if(name.equals("wild_rice"))valid=canPlace(existing,name);
            e.setBuildable(valid&&(name.equals("propelplant_cane")||e.isBuildable()));return;
        }
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void placed(BlockPlaceEvent e){if(!isWild(e.getBlockPlaced()))return;var block=e.getBlockPlaced();if(rice(block)){var bottom=(org.bukkit.block.data.type.SmallDripleaf)block.getBlockData();bottom.setHalf(Bisected.Half.BOTTOM);bottom.setWaterlogged(true);block.setBlockData(bottom,false);var upper=(org.bukkit.block.data.type.SmallDripleaf)bottom.clone();upper.setHalf(Bisected.Half.TOP);upper.setWaterlogged(false);block.getRelative(BlockFace.UP).setBlockData(upper,false);}render(block);if(propel(block)&&propel(block.getRelative(BlockFace.DOWN)))render(block.getRelative(BlockFace.DOWN));}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void spread(BlockSpreadEvent e){if(propel(e.getSource()))e.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent e){var block=root(e.getBlock());if(block==null)return;var display=blocks.display(block);if(removing.contains(display.getUniqueId()))return;e.setCancelled(true);if(!survives(block)){drop(block,loot(block,new ItemStack(Material.AIR),null,null));remove(block,null);}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void burned(BlockBurnEvent e){var block=root(e.getBlock());if(block!=null)remove(block,e.getBlock());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void brokenByBlock(io.papermc.paper.event.block.BlockBreakBlockEvent e){var block=root(e.getBlock());if(block==null)return;e.getDrops().clear();e.getDrops().addAll(loot(block,new ItemStack(Material.AIR),null,null));remove(block,e.getBlock());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList(),e.getYield());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void explode(BlockExplodeEvent e){explosion(e.blockList(),e.getYield());}
    private void explosion(List<Block> list,float yield){for(var iterator=list.iterator();iterator.hasNext();){var clicked=iterator.next();var block=root(clicked);if(block==null)continue;drop(block,loot(block,new ItemStack(Material.AIR),null,yield));remove(block,null);iterator.remove();}}
    void randomTick(Block block,net.minecraft.util.RandomSource random){
        if(!propel(block)||propel(block.getRelative(BlockFace.UP)))return;
        if(!pearl(block)&&random.nextInt(8)==0)pearl(block,true);
        var above=block.getRelative(BlockFace.UP);
        if(above.isEmpty()&&!(propel(block.getRelative(BlockFace.DOWN))&&propel(block.getRelative(0,-2,0)))&&random.nextInt(12)==0){boolean ripe=pearl(block);pearl(block,false);place(above,"propelplant_cane",plugin.item("farmstead_feast:propelplant_cane"));pearl(above,ripe);render(block);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void plantPropel(PlayerInteractEvent e){
        if(e.getAction()!=Action.RIGHT_CLICK_BLOCK||e.useItemInHand()==Event.Result.DENY||e.useInteractedBlock()==Event.Result.DENY||!plugin.isItem(e.getItem(),"farmstead_feast:propelplant_cane"))return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);
        var player=e.getPlayer();var nativePlayer=((CraftPlayer)player).getHandle();var clicked=e.getClickedBlock();var point=e.getClickedPosition();
        var hit=new net.minecraft.world.phys.Vec3(clicked.getX()+(point==null?.5:point.getX()),clicked.getY()+(point==null?.5:point.getY()),clicked.getZ()+(point==null?.5:point.getZ()));
        var context=new net.minecraft.world.item.context.BlockPlaceContext(nativePlayer,e.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND,CraftItemStack.asNMSCopy(e.getItem()),new net.minecraft.world.phys.BlockHitResult(hit,net.minecraft.core.Direction.valueOf(e.getBlockFace().name()),new BlockPos(clicked.getX(),clicked.getY(),clicked.getZ()),false));
        if(!context.canPlace()||!nativePlayer.mayUseItemAt(context.getClickedPos(),context.getClickedFace(),context.getItemInHand()))return;
        var at=context.getClickedPos();var target=clicked.getWorld().getBlockAt(at.getX(),at.getY(),at.getZ());
        if(!target.getWorld().getWorldBorder().isInside(target.getLocation())||at.getY()<=target.getWorld().getMinHeight()||at.getY()>=target.getWorld().getMaxHeight()||!canPlace(target,"propelplant_cane"))return;
        var before=target.getState();var protection=new BlockPlaceEvent(target,before,clicked,e.getItem(),player,!nativePlayer.level().getServer().isUnderSpawnProtection((net.minecraft.server.level.ServerLevel)nativePlayer.level(),at,nativePlayer),e.getHand());
        Bukkit.getPluginManager().callEvent(protection);
        if(protection.isCancelled()||!protection.canBuild()){blocks.forget(target);before.update(true,false);return;}
        if(!propel(target))place(target,"propelplant_cane",e.getItem());
        if(player.getGameMode()!=GameMode.CREATIVE){var held=player.getInventory().getItem(e.getHand());held.subtract(1);player.getInventory().setItem(e.getHand(),held);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void harvest(PlayerInteractEvent e){
        var block=e.getClickedBlock();if(e.getAction()!=Action.RIGHT_CLICK_BLOCK||block==null||!pearl(block)||e.useInteractedBlock()==Event.Result.DENY||e.getItem()!=null&&e.getItem().getType()==Material.BONE_MEAL)return;
        e.setCancelled(true);drop(block,List.of(plugin.item("farmstead_feast:propelpearl").asQuantity(1+((CraftWorld)block.getWorld()).getHandle().getRandom().nextInt(2))));pearl(block,false);block.getWorld().playSound(block.getLocation(),Sound.BLOCK_SWEET_BERRY_BUSH_PICK_BERRIES,1,.8f);
    }
    boolean boost(Block block,boolean automatic){
        var root=root(block);if(root==null)return false;String name=blocks.kind(root);var random=((CraftWorld)root.getWorld()).getHandle().getRandom();
        if(name.equals("propelplant_cane")){pearl(root,true);return true;}
        if(name.equals("mature_dandelion")){drop(root,List.of(plugin.item("farmstead_feast:mature_dandelion")));return true;}
        if(name.equals("wild_rice")){if(automatic||random.nextFloat()<.3f)drop(root,List.of(plugin.item("farmstead_feast:wild_rice")));return true;}
        if(!name.equals("sandy_shrub")){
            if(!automatic&&random.nextFloat()>=.8f)return true;int count=0;for(int x=-4;x<=4;x++)for(int y=-1;y<=1;y++)for(int z=-4;z<=4;z++)if(name.equals(blocks.kind(root.getRelative(x,y,z)))&&++count>=10)return true;
            var at=root.getRelative(random.nextInt(3)-1,random.nextInt(2)-random.nextInt(2),random.nextInt(3)-1);
            for(int i=0;i<4;i++){if(canPlace(at,name))root=at;at=root.getRelative(random.nextInt(3)-1,random.nextInt(2)-random.nextInt(2),random.nextInt(3)-1);}
            if(canPlace(at,name))place(at,name,plugin.item("farmstead_feast:"+name));return true;
        }
        // Sandy Shrub delegates to its original 32-attempt configured patch.
        for(int i=0;i<32;i++){var at=root.getRelative(random.nextInt(3)-random.nextInt(3),1+random.nextInt(4)-random.nextInt(4),random.nextInt(3)-random.nextInt(3));if(canPlace(at,name))place(at,name,plugin.item("farmstead_feast:"+name));}return true;
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void interact(PlayerInteractEvent e){if(e.getAction()!=Action.RIGHT_CLICK_BLOCK||e.getClickedBlock()==null||root(e.getClickedBlock())==null||e.useInteractedBlock()==Event.Result.DENY||e.useItemInHand()==Event.Result.DENY||e.getItem()==null||e.getItem().getType()!=Material.BONE_MEAL)return;e.setCancelled(true);boost(e.getClickedBlock(),false);if(e.getPlayer().getGameMode()!=GameMode.CREATIVE){var held=e.getPlayer().getInventory().getItem(e.getHand());held.subtract(1);e.getPlayer().getInventory().setItem(e.getHand(),held);}e.getClickedBlock().getWorld().spawnParticle(Particle.HAPPY_VILLAGER,e.getClickedBlock().getLocation().add(.5,.5,.5),15,.35,.35,.35);}
    private Block owner(Entity entity){if(entity.getScoreboardTags().contains("farmstead_feast.wild_plant_interaction")&&entity.getVehicle() instanceof ItemDisplay display){var block=display.getLocation().getBlock();if(isWild(block)&&blocks.display(block).equals(display))return block;}return null;}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void interact(PlayerInteractEntityEvent e){
        var block=owner(e.getRightClicked());if(block==null)return;e.setCancelled(true);var player=((CraftPlayer)e.getPlayer()).getHandle();var hand=e.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;
        var pos=new BlockPos(block.getX(),block.getY(),block.getZ());var start=player.getEyePosition();var shape=net.minecraft.world.phys.shapes.Shapes.box(.125,0,.125,.875,rice(block)?2:propel(block)?1:.8125,.875);var hit=shape.clip(start,start.add(player.getViewVector(1).scale(player.blockInteractionRange())),pos);if(hit==null)return;
        if(e.getPlayer().getInventory().getItem(e.getHand()).getType()==Material.BONE_MEAL){var event=new PlayerInteractEvent(e.getPlayer(),Action.RIGHT_CLICK_BLOCK,e.getPlayer().getInventory().getItem(e.getHand()),block,BlockFace.valueOf(hit.getDirection().name()),e.getHand());Bukkit.getPluginManager().callEvent(event);}
        else player.gameMode.useItemOn(player,player.level(),player.getItemInHand(hand),hand,hit);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void attack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent e){var block=owner(e.getAttacked());if(block!=null){e.setCancelled(true);e.getPlayer().breakBlock(block);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent e){var block=root(e.getBlock());if(block!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),blocks.original(blocks.display(block)),e.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent e){var block=owner(e.getEntity());if(block!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),blocks.original(blocks.display(block)),e.getTargetSlot());}}
}
