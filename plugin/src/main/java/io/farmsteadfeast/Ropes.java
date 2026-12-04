package io.farmsteadfeast;

import com.google.gson.*;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.shapes.Shapes;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.*;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** Original rope states and interactions on owned, persistent vanilla carriers. */
final class Ropes implements Listener {
    static final Set<String> NAMES=Set.of("rope","rope_fence","rope_fence_gate","safety_net");
    private static final List<BlockFace> SIDES=List.of(BlockFace.NORTH,BlockFace.EAST,BlockFace.SOUTH,BlockFace.WEST);
    private final FarmsteadFeast plugin;
    private final Crates blocks;
    private final JsonObject states;
    private final NamespacedKey propsKey;
    private final Set<UUID> reeling=new HashSet<>();
    private boolean bridging;
    private final Map<UUID,Double> falling=new HashMap<>();
    private final Set<ItemDisplay> nets=new HashSet<>();
    Ropes(FarmsteadFeast plugin,Crates blocks,JsonObject spec){this.plugin=plugin;this.blocks=blocks;states=spec.getAsJsonObject("states");propsKey=new NamespacedKey(plugin,"rope_properties");}
    boolean owns(Block block){return NAMES.contains(Objects.toString(blocks.kind(block),""));}
    boolean rope(Block block){return "rope".equals(blocks.kind(block));}
    void restore(Block block,ItemStack original){
        if(!block.isEmpty()&&block.getType()!=Material.WATER&&block.getType()!=Material.WHEAT){block.getWorld().dropItemNaturally(block.getLocation(),original.asOne());return;}
        blocks.create(block,"rope",original,BlockFace.UP,false);connections(block,true,BlockFace.UP,null);
    }
    private BlockPos pos(Block block){return new BlockPos(block.getX(),block.getY(),block.getZ());}
    private net.minecraft.server.level.ServerLevel level(Block block){return ((CraftWorld)block.getWorld()).getHandle();}
    private Map<String,String> properties(Block block){var display=blocks.display(block);var result=new LinkedHashMap<String,String>();if(display!=null){String value=display.getPersistentDataContainer().get(propsKey,PersistentDataType.STRING);if(value!=null)for(var entry:JsonParser.parseString(value).getAsJsonObject().entrySet())result.put(entry.getKey(),entry.getValue().getAsString());}return result;}
    private void save(Block block,Map<String,String> values){var json=new JsonObject();values.forEach(json::addProperty);blocks.display(block).getPersistentDataContainer().set(propsKey,PersistentDataType.STRING,json.toString());render(block);}
    private boolean ties(Block neighbor){var state=level(neighbor).getBlockState(pos(neighbor));return rope(neighbor)||state.getBlock() instanceof net.minecraft.world.level.block.IronBarsBlock||state.is(net.minecraft.tags.BlockTags.WALLS);}
    private boolean solid(Block neighbor,BlockFace face){var state=level(neighbor).getBlockState(pos(neighbor));return !net.minecraft.world.level.block.Block.isExceptionForConnection(state)&&state.isFaceSturdy(level(neighbor),pos(neighbor),Direction.valueOf(face.name()));}
    private boolean connects(Block block,BlockFace face,boolean initial,boolean horizontal){var neighbor=block.getRelative(face);if(rope(block))return ties(neighbor)||(initial&&horizontal&&solid(neighbor,face.getOppositeFace()));String name=Objects.toString(blocks.kind(neighbor),"");return name.equals("rope_fence")||solid(neighbor,face.getOppositeFace())||(name.equals("rope_fence_gate")&&net.minecraft.world.level.block.FenceGateBlock.connectsToDirection(level(neighbor).getBlockState(pos(neighbor)),Direction.valueOf(face.name())));}
    private boolean nativeConnections(Block block){
        if(owns(block)||!(block.getBlockData() instanceof MultipleFacing data))return false;var state=level(block).getBlockState(pos(block));boolean fence=state.getBlock() instanceof net.minecraft.world.level.block.FenceBlock,bars=state.getBlock() instanceof net.minecraft.world.level.block.IronBarsBlock;
        if((!fence&&!bars)||SIDES.stream().noneMatch(face->fence?"rope_fence".equals(blocks.kind(block.getRelative(face))):rope(block.getRelative(face))))return false;
        for(var face:SIDES){var neighbor=block.getRelative(face);var next=level(neighbor).getBlockState(pos(neighbor));var direction=Direction.valueOf(face.getOppositeFace().name());boolean sturdy=next.isFaceSturdy(level(neighbor),pos(neighbor),direction);boolean connected=fence?("rope_fence".equals(blocks.kind(neighbor))||((net.minecraft.world.level.block.FenceBlock)state.getBlock()).connectsTo(next,sturdy,direction)):(rope(neighbor)||((net.minecraft.world.level.block.IronBarsBlock)state.getBlock()).attachsTo(next,sturdy));data.setFace(face,connected);}block.setBlockData(data,false);return true;
    }
    private void connections(Block block,boolean initial,BlockFace clicked,BlockFace changed){
        if(!owns(block)||block.getType()==Material.MOVING_PISTON)return;var values=properties(block);String name=blocks.kind(block);
        if(name.equals("rope")||name.equals("rope_fence"))for(var face:SIDES)if(initial||changed==face)values.put(face.name().toLowerCase(Locale.ROOT),Boolean.toString(connects(block,face,initial,SIDES.contains(clicked))));
        if(name.equals("rope"))values.put("tied_to_bell",Boolean.toString(block.getRelative(BlockFace.UP).getType()==Material.BELL));
        if(name.equals("rope_fence")){var data=(org.bukkit.block.data.type.Fence)block.getBlockData();for(var face:SIDES)data.setFace(face,Boolean.parseBoolean(values.get(face.name().toLowerCase(Locale.ROOT))));block.setBlockData(data,false);}
        if(name.equals("rope_fence_gate")){
            var data=(org.bukkit.block.data.type.Gate)block.getBlockData();if(!initial&&changed!=null&&SIDES.contains(changed)){var facing=data.getFacing();boolean side=(facing==BlockFace.NORTH||facing==BlockFace.SOUTH)?changed==BlockFace.EAST||changed==BlockFace.WEST:changed==BlockFace.NORTH||changed==BlockFace.SOUTH;if(side)data.setInWall(Tag.WALLS.isTagged(block.getRelative(changed).getType())&&Tag.WALLS.isTagged(block.getRelative(changed.getOppositeFace()).getType()));}
            block.setBlockData(data,false);values.put("facing",data.getFacing().name().toLowerCase(Locale.ROOT));values.put("open",Boolean.toString(data.isOpen()));values.put("in_wall",Boolean.toString(data.isInWall()));
        }
        save(block,values);
        for(var face:SIDES)nativeConnections(block.getRelative(face));
    }
    private boolean matches(JsonObject condition,Map<String,String> values){
        for(var entry:condition.entrySet()){
            if(entry.getKey().equals("OR")){boolean any=false;for(var choice:entry.getValue().getAsJsonArray())any|=matches(choice.getAsJsonObject(),values);if(!any)return false;}
            else if(entry.getKey().equals("AND")){for(var choice:entry.getValue().getAsJsonArray())if(!matches(choice.getAsJsonObject(),values))return false;}
            else if(!Arrays.asList(entry.getValue().getAsString().split("\\|",-1)).contains(values.get(entry.getKey())))return false;
        }return true;
    }
    private List<JsonObject> models(String name,Map<String,String> values){var result=new ArrayList<JsonObject>();var definition=states.getAsJsonObject(name);if(definition.has("multipart")){for(var part:definition.getAsJsonArray("multipart")){var row=part.getAsJsonObject();if(!row.has("when")||matches(row.getAsJsonObject("when"),values))result.add(row.getAsJsonObject("apply"));}}else for(var entry:definition.getAsJsonObject("variants").entrySet()){boolean match=true;for(var property:entry.getKey().split(",")){if(property.isEmpty())continue;var pair=property.split("=",2);if(!Objects.equals(values.get(pair[0]),pair[1])){match=false;break;}}if(match){result.add(entry.getValue().getAsJsonObject());break;}}return result;}
    private void model(ItemDisplay display,JsonObject model){var item=display.getItemStack();var key=Key.key(model.get("model").getAsString());if(!key.equals(item.getData(DataComponentTypes.ITEM_MODEL))){item.setData(DataComponentTypes.ITEM_MODEL,key);display.setItemStack(item);}var transform=display.getTransformation();transform.getLeftRotation().rotationX((float)Math.toRadians(model.has("x")?model.get("x").getAsDouble():0));display.setTransformation(transform);display.setRotation(180+(model.has("y")?model.get("y").getAsFloat():0),0);}
    void render(Block block){
        if(!owns(block)||block.getType()==Material.MOVING_PISTON)return;var root=blocks.display(block);boolean net=blocks.kind(block).equals("safety_net");if(net)nets.add(root);else nets.remove(root);var handle=((org.bukkit.craftbukkit.entity.CraftEntity)root).getHandle();double base=block.getY()+(net?7/16.0:0);if(handle.getY()!=base){handle.setPos(block.getX()+.5,base,block.getZ()+.5);for(var passenger:handle.getPassengers())passenger.setPos(handle.getX(),base,handle.getZ());}var rootTransform=root.getTransformation();rootTransform.getTranslation().y=net?1/16f:.5f;root.setTransformation(rootTransform);var parts=models(blocks.kind(block),properties(block));if(parts.isEmpty())throw new IllegalStateException("No source rope model at "+block);model(root,parts.getFirst());
        var children=root.getPassengers().stream().filter(e->e instanceof ItemDisplay).map(e->(ItemDisplay)e).toList();for(int i=0;i<Math.max(children.size(),parts.size()-1);i++){if(i>=parts.size()-1){children.get(i).remove();continue;}var child=i<children.size()?children.get(i):block.getWorld().spawn(root.getLocation(),ItemDisplay.class);if(i>=children.size()){child.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);child.setItemStack(new ItemStack(Material.BARRIER));var transform=child.getTransformation();transform.getTranslation().y=net?1/16f:.5f;child.setTransformation(transform);root.addPassenger(child);}var pose=child.getTransformation();pose.getTranslation().y=net?1/16f:.5f;child.setTransformation(pose);model(child,parts.get(i+1));child.setBrightness(root.getBrightness());}
        // The invisible slab still occludes its supporting floor in chunk geometry.
        var floor=root.getPassengers().stream().filter(e->e instanceof BlockDisplay&&e.getScoreboardTags().contains("farmstead_feast.net_floor")).map(e->(BlockDisplay)e).findFirst().orElse(null);
        if(net&&block.getRelative(BlockFace.DOWN).getType().isOccluding()){
            if(floor==null){floor=block.getWorld().spawn(root.getLocation(),BlockDisplay.class);floor.addScoreboardTag("farmstead_feast.net_floor");var transform=floor.getTransformation();transform.getTranslation().set(-.5f,-23/16f,-.5f);floor.setTransformation(transform);root.addPassenger(floor);}
            var below=block.getRelative(BlockFace.DOWN).getBlockData();if(!floor.getBlock().equals(below))floor.setBlock(below);floor.setBrightness(root.getBrightness());
        }else if(floor!=null)floor.remove();
        Interaction hit=root.getPassengers().stream().filter(e->e instanceof Interaction).map(e->(Interaction)e).findFirst().orElse(null);if(hit==null){hit=block.getWorld().spawn(root.getLocation(),Interaction.class);hit.setResponsive(true);hit.addScoreboardTag("farmstead_feast.rope_interaction");root.addPassenger(hit);}var values=properties(block);hit.setInteractionWidth(rope(block)&&SIDES.stream().noneMatch(face->Boolean.parseBoolean(values.get(face.name().toLowerCase(Locale.ROOT))))?.125f:net?1:1.01f);hit.setInteractionHeight(rope(block)?1:net?.125f:1.501f);
        if(rope(block))root.addScoreboardTag("farmstead_feast.rope_backing");else root.removeScoreboardTag("farmstead_feast.rope_backing");root.addScoreboardTag("farmstead_feast.hidden_backing");plugin.hidePlant(root);
    }
    void start(){for(var display:blocks.anchors(NAMES))render(display.getLocation().getBlock());Bukkit.getScheduler().runTaskTimer(plugin,this::bounce,1,1);}
    private Block owner(Entity entity){if(entity.getScoreboardTags().contains("farmstead_feast.rope_interaction")&&entity.getVehicle() instanceof ItemDisplay display){var block=display.getLocation().getBlock();if(owns(block)&&blocks.display(block).equals(display))return block;}return null;}
    @EventHandler public void loaded(org.bukkit.event.world.EntitiesLoadEvent event){for(var entity:event.getEntities())if(entity instanceof ItemDisplay&&owns(entity.getLocation().getBlock()))render(entity.getLocation().getBlock());}
    private net.minecraft.world.phys.BlockHitResult hit(Block block,Player player){
        String name=blocks.kind(block);var shape=Shapes.box(7/16.0,0,7/16.0,9/16.0,1,9/16.0);var values=properties(block);
        if(name.equals("safety_net"))shape=Shapes.box(0,7/16.0,0,1,9/16.0,1);
        else if(name.equals("rope_fence_gate")||name.equals("rope_fence"))shape=Shapes.box(-.005,0,-.005,1.005,1.501,1.005);
        else for(var face:SIDES)if(Boolean.parseBoolean(values.get(face.name().toLowerCase(Locale.ROOT))))shape=Shapes.or(shape,Shapes.box(face==BlockFace.WEST?0:7/16.0,0,face==BlockFace.NORTH?0:7/16.0,face==BlockFace.EAST?1:9/16.0,1,face==BlockFace.SOUTH?1:9/16.0));
        var actor=((CraftPlayer)player).getHandle();var start=actor.getEyePosition();return shape.clip(start,start.add(actor.getViewVector(1).scale(actor.blockInteractionRange())),pos(block));
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void use(PlayerInteractEvent event){
        if(bridging||event.getAction()!=Action.RIGHT_CLICK_BLOCK||event.getClickedBlock()==null||event.useItemInHand()==Event.Result.DENY||event.useInteractedBlock()==Event.Result.DENY)return;
        String id=plugin.identity(event.getItem());String name=id.startsWith("farmstead_feast:")?id.substring("farmstead_feast:".length()):"";var clicked=event.getClickedBlock();
        if(NAMES.contains(name)){event.setCancelled(true);place(event,name);return;}
        if(!owns(clicked))return;
        if(rope(clicked)){if(event.getPlayer().isSneaking()&&(event.getItem()==null||event.getItem().isEmpty())){event.setCancelled(true);reel(clicked,event.getPlayer());return;}if(!event.getPlayer().isSneaking()&&ring(clicked)){event.setCancelled(true);return;}}
        if(blocks.kind(clicked).equals("rope_fence_gate")&&(!event.getPlayer().isSneaking()||event.getItem()==null||event.getItem().isEmpty())){event.setCancelled(true);var data=(org.bukkit.block.data.type.Gate)clicked.getBlockData();if(!data.isOpen()&&data.getFacing()==event.getPlayer().getFacing().getOppositeFace())data.setFacing(event.getPlayer().getFacing());data.setOpen(!data.isOpen());clicked.setBlockData(data,false);gateSound(clicked,data.isOpen());connections(clicked,false,BlockFace.UP,null);return;}
        if(rope(clicked)&&event.getItem()!=null&&!event.getItem().isEmpty()){
            event.setCancelled(true);var old=clicked.getBlockData();clicked.setType(Material.IRON_CHAIN,false);bridging=true;
            try{var player=((CraftPlayer)event.getPlayer()).getHandle();var hand=event.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;var point=event.getClickedPosition();var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(clicked.getX()+(point==null?.5:point.getX()),clicked.getY()+(point==null?.5:point.getY()),clicked.getZ()+(point==null?.5:point.getZ())),Direction.valueOf(event.getBlockFace().name()),pos(clicked),false);player.gameMode.useItemOn(player,player.level(),player.getItemInHand(hand),hand,hit);}finally{bridging=false;clicked.setBlockData(old,false);}
        }
    }
    private void place(PlayerInteractEvent event,String name){
        var clicked=event.getClickedBlock();var actor=((CraftPlayer)event.getPlayer()).getHandle();var hand=event.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;var held=actor.getItemInHand(hand);var point=event.getClickedPosition();var hit=new net.minecraft.world.phys.BlockHitResult(new net.minecraft.world.phys.Vec3(clicked.getX()+(point==null?.5:point.getX()),clicked.getY()+(point==null?.5:point.getY()),clicked.getZ()+(point==null?.5:point.getZ())),Direction.valueOf(event.getBlockFace().name()),pos(clicked),false);var context=new BlockPlaceContext(actor,hand,held,hit);var at=context.getClickedPos();boolean spooling=false;
        if(name.equals("rope")&&rope(clicked)){
            spooling=true;var direction=actor.isSecondaryUseActive()?Direction.valueOf(event.getBlockFace().name()):Direction.DOWN;at=pos(clicked).relative(direction);
            while(at.getY()>=clicked.getWorld().getMinHeight()&&at.getY()<clicked.getWorld().getMaxHeight()&&rope(clicked.getWorld().getBlockAt(at.getX(),at.getY(),at.getZ()))){if(direction!=Direction.DOWN)return;at=at.relative(direction);}context=BlockPlaceContext.at(context,at,direction);
        }else if(rope(clicked))at=pos(clicked).relative(Direction.valueOf(event.getBlockFace().name()));
        var level=actor.level();if(at.getY()<clicked.getWorld().getMinHeight()||at.getY()>=clicked.getWorld().getMaxHeight()||!level.getWorldBorder().isWithinBounds(at)||!actor.mayUseItemAt(at,context.getClickedFace(),held)||!level.mayInteract(actor,at))return;
        var existing=level.getBlockState(at);if(!existing.canBeReplaced(context)||(spooling&&!existing.getFluidState().isEmpty()&&!existing.getFluidState().is(net.minecraft.tags.FluidTags.WATER)))return;
        var target=clicked.getWorld().getBlockAt(at.getX(),at.getY(),at.getZ());boolean water=existing.getFluidState().is(net.minecraft.tags.FluidTags.WATER);
        var state=switch(name){case "rope"->water?Blocks.LADDER.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,true):Blocks.VINE.defaultBlockState();case "rope_fence"->Blocks.OAK_FENCE.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,water);case "rope_fence_gate"->Blocks.OAK_FENCE_GATE.getStateForPlacement(context);default->Blocks.STONE_SLAB.defaultBlockState().setValue(BlockStateProperties.WATERLOGGED,water);};
        var shape=name.equals("rope")?Shapes.empty():name.equals("safety_net")?Shapes.box(0,7/16.0,0,1,9/16.0,1):state.getCollisionShape(level,at);boolean unobstructed=level.isUnobstructed(actor,shape.move(at.getX(),at.getY(),at.getZ()));var canBuild=new BlockCanBuildEvent(target,event.getPlayer(),org.bukkit.craftbukkit.block.data.CraftBlockData.createData(state),unobstructed,event.getHand());Bukkit.getPluginManager().callEvent(canBuild);if(!canBuild.isBuildable())return;
        var original=target.getState();target.setBlockData(org.bukkit.craftbukkit.block.data.CraftBlockData.createData(state),false);var placement=org.bukkit.craftbukkit.event.CraftEventFactory.callBlockPlaceEvent(level,actor,hand,original,pos(clicked));if(placement.isCancelled()||!placement.canBuild()||!net.minecraft.world.item.ItemStack.isSameItemSameComponents(held,actor.getItemInHand(hand))){original.update(true,false);return;}
        var data=target.getBlockData();blocks.create(target,name,CraftItemStack.asBukkitCopy(held),event.getBlockFace(),false);target.setBlockData(data,false);connections(target,true,event.getBlockFace(),null);if(!actor.getAbilities().instabuild)held.shrink(1);target.getWorld().playSound(target.getLocation(),name.equals("rope")||name.equals("safety_net")?Sound.BLOCK_WOOL_PLACE:Sound.BLOCK_WOOD_PLACE,SoundCategory.BLOCKS,1,.8f);level.gameEvent(actor,net.minecraft.world.level.gameevent.GameEvent.BLOCK_PLACE,at);
        for(var face:SIDES)connections(target.getRelative(face),false,BlockFace.UP,face.getOppositeFace());
    }
    private boolean ring(Block block){var at=block.getRelative(BlockFace.UP);for(int i=0;i<24&&at.getY()<at.getWorld().getMaxHeight();i++,at=at.getRelative(BlockFace.UP)){if(at.getBlockData() instanceof org.bukkit.block.data.type.Bell bell){var level=level(at);return ((net.minecraft.world.level.block.BellBlock)Blocks.BELL).attemptToRing(level,pos(at),Direction.valueOf(bell.getFacing().name()).getClockWise());}if(!rope(at))return false;}return false;}
    private void reel(Block block,Player player){if(!((CraftPlayer)player).getHandle().getAbilities().mayBuild)return;var bottom=block;while(bottom.getY()>bottom.getWorld().getMinHeight()&&rope(bottom.getRelative(BlockFace.DOWN)))bottom=bottom.getRelative(BlockFace.DOWN);var item=blocks.original(blocks.display(bottom));if(player.getGameMode()!=GameMode.CREATIVE){boolean room=false;for(var stack:player.getInventory().getStorageContents())if(stack==null||stack.isEmpty()||(stack.isSimilar(item)&&stack.getAmount()<stack.getMaxStackSize())){room=true;break;}if(!room)return;}reeling.add(player.getUniqueId());try{if(player.breakBlock(bottom)&&player.getGameMode()!=GameMode.CREATIVE)for(var remainder:player.getInventory().addItem(item).values())player.getWorld().dropItemNaturally(player.getLocation(),remainder);}finally{reeling.remove(player.getUniqueId());}}
    private void gateSound(Block block,boolean open){block.getWorld().playSound(block.getLocation(),"farmstead_feast:block.rope_fence_gate."+(open?"open":"close"),SoundCategory.BLOCKS,1,.9f+(float)Math.random()*.1f);level(block).gameEvent(null,open?net.minecraft.world.level.gameevent.GameEvent.BLOCK_OPEN:net.minecraft.world.level.gameevent.GameEvent.BLOCK_CLOSE,pos(block));}
    @EventHandler(priority=EventPriority.HIGHEST) public void redstone(BlockRedstoneEvent event){if(!"rope_fence_gate".equals(blocks.kind(event.getBlock())))return;var data=(org.bukkit.block.data.type.Gate)event.getBlock().getBlockData();boolean powered=event.getNewCurrent()>0;if(data.isPowered()!=powered){data.setPowered(powered);if(data.isOpen()!=powered){data.setOpen(powered);gateSound(event.getBlock(),powered);}event.getBlock().setBlockData(data,false);connections(event.getBlock(),false,BlockFace.UP,null);}event.setNewCurrent(event.getOldCurrent());}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void physics(BlockPhysicsEvent event){if(nativeConnections(event.getBlock()))event.setCancelled(true);else if(owns(event.getBlock())){event.setCancelled(true);var changed=event.getBlock().getFace(event.getSourceBlock());connections(event.getBlock(),false,BlockFace.UP,changed);}else if(event.getBlock().getBlockData() instanceof org.bukkit.block.data.type.Lantern lantern&&lantern.isHanging()&&rope(event.getBlock().getRelative(BlockFace.UP)))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void spread(BlockSpreadEvent event){if(owns(event.getSource())||owns(event.getBlock()))event.setCancelled(true);}
    // shortcut: slab collision cannot retain carpet piston destruction, use a client block implementation for exact parity.
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pushed(BlockPistonExtendEvent event){if(event.getBlocks().stream().anyMatch(block->"safety_net".equals(blocks.kind(block))))event.setCancelled(true);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pulled(BlockPistonRetractEvent event){if(event.getBlocks().stream().anyMatch(block->"safety_net".equals(blocks.kind(block))))event.setCancelled(true);}
    private void remove(Block block,boolean drop){var item=blocks.original(blocks.display(block));boolean water=block.getBlockData() instanceof Waterlogged wet&&wet.isWaterlogged();blocks.forget(block);block.setType(water?Material.WATER:Material.AIR,false);if(drop&&Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS)))block.getWorld().dropItemNaturally(block.getLocation(),item);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent event){if(!owns(event.getBlock()))return;event.setDropItems(false);var block=event.getBlock();var item=blocks.original(blocks.display(block));nets.remove(blocks.display(block));blocks.forget(block);if(event.getPlayer().getGameMode()!=GameMode.CREATIVE&&!reeling.contains(event.getPlayer().getUniqueId())&&Boolean.TRUE.equals(block.getWorld().getGameRuleValue(GameRule.DO_TILE_DROPS)))block.getWorld().dropItemNaturally(block.getLocation(),item);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void brokenByBlock(io.papermc.paper.event.block.BlockBreakBlockEvent event){if(owns(event.getBlock())){event.getDrops().clear();event.getDrops().add(blocks.original(blocks.display(event.getBlock())));remove(event.getBlock(),false);}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void exploded(EntityExplodeEvent event){explode(event.blockList(),event.getYield());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void exploded(BlockExplodeEvent event){explode(event.blockList(),event.getYield());}
    private void explode(List<Block> affected,float yield){for(var iterator=affected.iterator();iterator.hasNext();){var block=iterator.next();if(owns(block)){iterator.remove();remove(block,Math.random()<yield);}}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void attacked(io.papermc.paper.event.player.PrePlayerAttackEntityEvent event){var block=owner(event.getAttacked());if(block!=null){event.setCancelled(true);if(hit(block,event.getPlayer())!=null)event.getPlayer().breakBlock(block);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void interacted(PlayerInteractEntityEvent event){var block=owner(event.getRightClicked());if(block==null)return;event.setCancelled(true);var actor=((CraftPlayer)event.getPlayer()).getHandle();var hit=hit(block,event.getPlayer());if(hit==null)return;var hand=event.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND;actor.gameMode.useItemOn(actor,actor.level(),actor.getItemInHand(hand),hand,hit);}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void picked(io.papermc.paper.event.player.PlayerPickBlockEvent event){if(owns(event.getBlock())){event.setCancelled(true);Crates.pickItem(event.getPlayer(),blocks.original(blocks.display(event.getBlock())),event.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void picked(io.papermc.paper.event.player.PlayerPickEntityEvent event){var block=owner(event.getEntity());if(block!=null){event.setCancelled(true);Crates.pickItem(event.getPlayer(),blocks.original(blocks.display(block)),event.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void fall(EntityDamageEvent event){if(event.getCause()!=EntityDamageEvent.DamageCause.FALL)return;var entity=event.getEntity();var nativeEntity=((org.bukkit.craftbukkit.entity.CraftEntity)entity).getHandle();var at=entity.getLocation().subtract(0,.1,0).getBlock();if("safety_net".equals(blocks.kind(at))&&!nativeEntity.isSuppressingBounce())event.setCancelled(true);}
    private void bounce(){
        var next=new HashMap<UUID,Double>();var seen=new HashSet<UUID>();for(var display:List.copyOf(nets)){var block=display.getLocation().getBlock();if(!display.isValid()||!"safety_net".equals(blocks.kind(block))||blocks.display(block)!=display){nets.remove(display);continue;}if(!block.getWorld().isChunkLoaded(block.getX()>>4,block.getZ()>>4))continue;
            for(var nativeEntity:level(block).getEntities((net.minecraft.world.entity.Entity)null,new net.minecraft.world.phys.AABB(block.getX()-.5,block.getY(),block.getZ()-.5,block.getX()+1.5,block.getY()+5,block.getZ()+1.5),candidate->!(candidate instanceof net.minecraft.world.entity.Display||candidate instanceof net.minecraft.world.entity.Interaction))){if(!seen.add(nativeEntity.getUUID()))continue;var entity=nativeEntity.getBukkitEntity();double vy=entity.getVelocity().getY();var before=falling.get(entity.getUniqueId());
                if(before!=null&&before<0&&entity.isOnGround()&&entity.getLocation().getY()>=block.getY()+.49&&entity.getLocation().getY()<block.getY()+.57&&!nativeEntity.isSuppressingBounce()){double impact=before-(entity instanceof LivingEntity?0:nativeEntity.getGravity());var velocity=entity.getVelocity();velocity.setY(-impact*(entity instanceof LivingEntity?.6:.8));entity.setVelocity(velocity);entity.setFallDistance(0);vy=velocity.getY();}
                next.put(entity.getUniqueId(),vy);
            }
        }falling.clear();falling.putAll(next);
    }
}
