package io.farmsteadfeast;

import com.google.gson.*;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.player.*;
import org.bukkit.event.world.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import java.util.*;

/** FD serving stages and break rules; ordinary portions cannot become a whole feast. */
final class Feasts implements Listener {
    private final FarmsteadFeast plugin;
    private final Nourishment nourishment;
    private final NamespacedKey stateKey,ownerKey;
    private final Map<String,JsonObject> definitions=new LinkedHashMap<>();
    private final Map<String,State> loaded=new HashMap<>();
    private final Set<UUID> probing=new HashSet<>();
    private static final List<String> FACES=List.of("south","west","north","east");
    private static final class State {
        Block block;JsonObject spec;int remaining;String facing;ItemStack original;UUID display,interaction;
        State(Block block,JsonObject spec,int remaining,String facing,ItemStack original){this.block=block;this.spec=spec;this.remaining=remaining;this.facing=facing;this.original=original;}
    }
    Feasts(FarmsteadFeast plugin,Nourishment nourishment,JsonArray source){
        this.plugin=plugin;this.nourishment=nourishment;stateKey=new NamespacedKey(plugin,"feast_state");ownerKey=new NamespacedKey(plugin,"feast_owner");
        for(var v:source){var row=v.getAsJsonObject();definitions.put(row.get("source").getAsString(),row);}
    }
    private String pos(Block b){return b.getWorld().getUID()+":"+b.getX()+":"+b.getY()+":"+b.getZ();}
    void start(){
        for(var world:Bukkit.getWorlds())for(var chunk:world.getLoadedChunks())load(chunk);
        Bukkit.getScheduler().runTaskTimer(plugin,this::tick,5,5);
    }
    private void tick(){for(var state:List.copyOf(loaded.values())){
            if(!state.block.getWorld().isChunkLoaded(state.block.getX()>>4,state.block.getZ()>>4))continue;
            if(!(state.block.getState() instanceof Skull)||!supported(state.block))destroy(state,true);else {
                render(state);
                if(state.spec.get("source").getAsString().equals("gleaming_salad_block")&&Math.random()<.25*state.remaining)state.block.getWorld().spawnParticle(Particle.END_ROD,state.block.getLocation().add(.5,.5,.5),1,.25,0,.25,0);
            }
        }}
    void close(){for(var state:loaded.values()){save(state);plugin.comparatorSources().remove(state.block);}loaded.clear();}
    private boolean supported(Block b){return net.minecraft.world.level.block.Block.canSupportRigidBlock(((CraftWorld)b.getWorld()).getHandle(),new BlockPos(b.getX(),b.getY()-1,b.getZ()));}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=false) public void use(PlayerInteractEvent event){
        if(probing.contains(event.getPlayer().getUniqueId()))return;
        if(event.getAction()!=Action.RIGHT_CLICK_BLOCK)return;
        State state=loaded.get(pos(event.getClickedBlock()));
        if(state!=null){if(event.useInteractedBlock()==Event.Result.DENY)return;event.setUseItemInHand(Event.Result.DENY);event.setUseInteractedBlock(Event.Result.DENY);serve(state,event.getPlayer(),event.getHand());return;}
        if(event.useItemInHand()==Event.Result.DENY||event.getItem()==null)return;
        if(event.getClickedBlock().getType()==Material.COMPOSTER&&!event.getPlayer().isSneaking()&&CraftItemStack.asNMSCopy(event.getItem()).has(DataComponents.COMPOSTABLE))return;
        for(var spec:definitions.values())if(plugin.isItem(event.getItem(),spec.get("item").getAsString())){
            if(spec.get("sneak_place").getAsBoolean()&&!event.getPlayer().isSneaking())return;
            event.setUseItemInHand(Event.Result.DENY);event.setUseInteractedBlock(Event.Result.DENY);place(event,spec);return;
        }
    }
    private void place(PlayerInteractEvent event,JsonObject spec){
        var player=event.getPlayer();var nativePlayer=((CraftPlayer)player).getHandle();var clicked=event.getClickedBlock();var point=event.getClickedPosition();
        var hit=new Vec3(clicked.getX()+(point==null?.5:point.getX()),clicked.getY()+(point==null?.5:point.getY()),clicked.getZ()+(point==null?.5:point.getZ()));
        var context=new BlockPlaceContext(nativePlayer,event.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND,CraftItemStack.asNMSCopy(event.getItem()),new BlockHitResult(hit,Direction.valueOf(event.getBlockFace().name()),new BlockPos(clicked.getX(),clicked.getY(),clicked.getZ()),false));
        if(!context.canPlace()||!nativePlayer.mayUseItemAt(context.getClickedPos(),context.getClickedFace(),context.getItemInHand()))return;
        var p=context.getClickedPos();var block=clicked.getWorld().getBlockAt(p.getX(),p.getY(),p.getZ());
        if(p.getY()<block.getWorld().getMinHeight()||p.getY()>=block.getWorld().getMaxHeight()||!block.getWorld().getWorldBorder().isInside(block.getLocation())||!supported(block))return;
        var before=block.getState();block.setType(Material.PLAYER_HEAD,false);
        // The backing head has only the transparent profile; vanilla drops cannot recreate servings.
        var head=plugin.makeStack(JsonParser.parseString("{\"id\":\"minecraft:player_head\",\"components\":{\"minecraft:profile\":{\"texture\":\"cnk:block/transparent_head\"}}}").getAsJsonObject());
        ((CraftWorld)block.getWorld()).getHandle().getBlockEntity(p).applyComponentsFromItemStack(CraftItemStack.asNMSCopy(head));
        var protection=new BlockPlaceEvent(block,before,clicked,event.getItem(),player,!nativePlayer.level().getServer().isUnderSpawnProtection((net.minecraft.server.level.ServerLevel)nativePlayer.level(),p,nativePlayer),event.getHand());
        Bukkit.getPluginManager().callEvent(protection);
        if(protection.isCancelled()||!protection.canBuild()){before.update(true,false);return;}
        String face=FACES.get(Math.floorMod(Math.round(player.getYaw()/90),4));if(!spec.get("pie").getAsBoolean())face=FACES.get((FACES.indexOf(face)+2)%4);
        var original=event.getItem().asOne();var state=new State(block,spec,spec.getAsJsonArray("servings").size(),face,original);loaded.put(pos(block),state);render(state);save(state);
        if(player.getGameMode()!=GameMode.CREATIVE){var held=player.getInventory().getItem(event.getHand());held.subtract(1);player.getInventory().setItem(event.getHand(),held);}
        block.getWorld().playSound(block.getLocation(),spec.get("pie").getAsBoolean()?Sound.BLOCK_WOOL_PLACE:Sound.BLOCK_WOOD_PLACE,1,1);
        if(!spec.get("pie").getAsBoolean()){
            var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_feast"));if(advancement!=null)player.getAdvancementProgress(advancement).awardCriteria(spec.get("source").getAsString().replace("_block",""));
        }
    }
    private void serve(State state,Player player,EquipmentSlot hand){
        if(state.remaining==0){state.block.getWorld().playSound(state.block.getLocation(),Sound.BLOCK_WOOD_BREAK,.8f,.8f);destroy(state,true);return;}
        var spec=state.spec;boolean pie=spec.get("pie").getAsBoolean()||spec.has("direct_food");var held=player.getInventory().getItem(hand);
        if(spec.has("direct_food")&&!held.isEmpty())return;
        boolean knife=false;var data=CraftItemStack.asNMSCopy(held).get(DataComponents.CUSTOM_DATA);if(data!=null)knife=data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("knife",false);
        boolean knifeStep=spec.has("knife_steps")&&state.remaining>spec.getAsJsonArray("servings").size()-spec.get("knife_steps").getAsInt();
        if(knifeStep&&!knife){player.sendActionBar(net.kyori.adventure.text.Component.text("Cut with knife"));return;}
        String servingId=spec.getAsJsonArray("servings").get(state.remaining-1).getAsString();var serving=plugin.item(servingId);
        var containerId=spec.getAsJsonArray("containers").get(state.remaining-1);
        if(!containerId.isJsonNull()){
            var container=net.minecraft.world.item.ItemStackTemplate.fromNonEmptyStack(CraftItemStack.asNMSCopy(plugin.item(containerId.getAsString())));
            var stack=CraftItemStack.asNMSCopy(serving);stack.set(DataComponents.USE_REMAINDER,new net.minecraft.world.item.component.UseRemainder(container));serving=CraftItemStack.asBukkitCopy(stack);
        }
        if(spec.has("direct_food"))serving=plugin.makeStack(spec.getAsJsonArray("direct_food").get(state.remaining-1).getAsJsonObject());
        if(pie&&!knife){
            if(player.getFoodLevel()>=20&&nourishment.remaining(player)<=0)return;
            var stack=CraftItemStack.asNMSCopy(serving);var food=stack.get(DataComponents.FOOD);var consumable=stack.get(DataComponents.CONSUMABLE);if(food==null)return;
            food.onConsume(((CraftPlayer)player).getHandle().level(),((CraftPlayer)player).getHandle(),stack,consumable);
            if(consumable!=null)for(var effect:consumable.onConsumeEffects())effect.apply(((CraftPlayer)player).getHandle().level(),stack,((CraftPlayer)player).getHandle());
        }else if(!pie){
            var remainder=CraftItemStack.asNMSCopy(serving).get(DataComponents.USE_REMAINDER);
            if(remainder!=null){
                var container=CraftItemStack.asBukkitCopy(remainder.convertInto().create());
                if(held.isEmpty()||held.getType()!=container.getType()||!plugin.isItem(held,container.getType().getKey().toString())){player.sendActionBar(Component.translatable("block.farmstead_feast.feast.use_container",Component.translatable(container.translationKey())));return;}
                if(player.getGameMode()!=GameMode.CREATIVE){held.subtract(1);player.getInventory().setItem(hand,held);}
            }
        }
        state.remaining--;save(state);
        if(pie&&knife)((CraftPlayer)player).getHandle().awardStat(net.minecraft.stats.Stats.ITEM_USED.get(CraftItemStack.asNMSCopy(held).getItem()));
        if(!pie||knife){if(pie||knifeStep){state.block.getWorld().dropItem(state.block.getLocation().add(.5,.3,.5),serving);}else for(var left:player.getInventory().addItem(serving).values())player.getWorld().dropItem(player.getLocation(),left);}
        state.block.getWorld().playSound(state.block.getLocation(),pie&&!knife?"minecraft:entity.generic.eat":pie?"farmstead_feast:block.food.slice":"farmstead_feast:block.food.take_portion",SoundCategory.BLOCKS,pie?.8f:1,pie?.8f:1);
        if(!spec.get("source").getAsString().equals("rice_roll_medley_block"))state.block.getWorld().spawnParticle(Particle.ITEM,state.block.getLocation().add(.5,pie?.3:.5,.5),3,.1,.1,.1,.001,state.original);
        if(state.remaining==0&&!spec.get("leftovers").getAsBoolean())destroy(state,true);else render(state);
    }
    private void render(State state){
        plugin.comparatorSources().put(state.block,state.remaining);
        var world=state.block.getWorld();var stage=state.spec.getAsJsonObject("models").getAsJsonObject(""+state.remaining);if(stage==null)return;var model=stage.getAsJsonObject(state.facing);
        Entity entity=state.display==null?null:world.getEntity(state.display);
        if(!(entity instanceof ItemDisplay)){var display=world.spawn(state.block.getLocation().add(.5,.5,.5),ItemDisplay.class);display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);display.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(state.block));state.display=display.getUniqueId();entity=display;}
        var display=(ItemDisplay)entity;String name=model.get("model").getAsString();
        if(!display.getItemStack().hasData(DataComponentTypes.ITEM_MODEL)||!display.getItemStack().getData(DataComponentTypes.ITEM_MODEL).asString().equals(name)){
            var item=new ItemStack(Material.BARRIER);item.setData(DataComponentTypes.ITEM_MODEL,Key.key(name));display.setItemStack(item);
        }
        display.setRotation(-model.get("yaw").getAsFloat(),0);
        if(state.spec.get("source").getAsString().equals("gleaming_salad_block"))display.setBrightness(state.remaining==0?null:new Display.Brightness(Math.max(state.remaining*3,state.block.getLightFromBlocks()),state.block.getLightFromSky()));
        entity=state.interaction==null?null:world.getEntity(state.interaction);
        if(!(entity instanceof Interaction)){var interaction=world.spawn(state.block.getLocation().add(.5,0,.5),Interaction.class);interaction.setInteractionWidth(.9f);interaction.setInteractionHeight(.5f);interaction.setResponsive(true);interaction.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(state.block));state.interaction=interaction.getUniqueId();}
    }
    private void save(State state){
        if(!(state.block.getState() instanceof Skull tile))return;
        var data=new JsonObject();data.addProperty("source",state.spec.get("source").getAsString());data.addProperty("remaining",state.remaining);data.addProperty("facing",state.facing);data.addProperty("original",Base64.getEncoder().encodeToString(state.original.serializeAsBytes()));
        if(state.display!=null)data.addProperty("display",state.display.toString());if(state.interaction!=null)data.addProperty("interaction",state.interaction.toString());
        tile.getPersistentDataContainer().set(stateKey,PersistentDataType.STRING,data.toString());tile.update(false,false);
    }
    private void load(Chunk chunk){
        for(var block:chunk.getTileEntities())if(block instanceof Skull tile){var text=tile.getPersistentDataContainer().get(stateKey,PersistentDataType.STRING);if(text==null||loaded.containsKey(pos(tile.getBlock())))continue;
            try{var data=JsonParser.parseString(text).getAsJsonObject();var spec=Objects.requireNonNull(definitions.get(data.get("source").getAsString()));int remaining=data.get("remaining").getAsInt();String face=data.get("facing").getAsString();if(remaining<0||remaining>spec.getAsJsonArray("servings").size()||!FACES.contains(face))throw new IllegalArgumentException("Invalid feast state");
                var state=new State(tile.getBlock(),spec,remaining,face,ItemStack.deserializeBytes(Base64.getDecoder().decode(data.get("original").getAsString())));if(data.has("display"))state.display=UUID.fromString(data.get("display").getAsString());if(data.has("interaction"))state.interaction=UUID.fromString(data.get("interaction").getAsString());loaded.put(pos(state.block),state);render(state);save(state);
            }catch(RuntimeException error){plugin.getLogger().log(java.util.logging.Level.SEVERE,"Unable to load feast at "+pos(tile.getBlock())+"; retaining block data",error);}
        }
    }
    private void destroy(State state,boolean drops){
        if(loaded.remove(pos(state.block))==null)return;
        plugin.comparatorSources().remove(state.block);
        if(drops)for(var value:state.spec.getAsJsonObject("drops").getAsJsonArray(""+state.remaining)){
            var item=value.getAsString().equals(state.spec.get("item").getAsString())?state.original.clone():plugin.item(value.getAsString());state.block.getWorld().dropItem(state.block.getLocation().add(.5,.3,.5),item);
        }
        for(var id:new UUID[]{state.display,state.interaction})if(id!=null){var entity=state.block.getWorld().getEntity(id);if(entity!=null)entity.remove();}
        if(state.block.getState() instanceof Skull)state.block.setType(Material.AIR,false);
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){var state=loaded.get(pos(e.getBlock()));if(state!=null){e.setDropItems(false);destroy(state,e.getPlayer().getGameMode()!=GameMode.CREATIVE);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void interact(PlayerInteractEntityEvent e){
        var key=e.getRightClicked().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var state=key==null?null:loaded.get(key);if(state==null)return;e.setCancelled(true);
        var check=new PlayerInteractEvent(e.getPlayer(),Action.RIGHT_CLICK_BLOCK,e.getPlayer().getInventory().getItem(e.getHand()),state.block,BlockFace.UP,e.getHand());check.setUseItemInHand(Event.Result.DENY);
        probing.add(e.getPlayer().getUniqueId());try{Bukkit.getPluginManager().callEvent(check);}finally{probing.remove(e.getPlayer().getUniqueId());}
        if(check.useInteractedBlock()!=Event.Result.DENY)serve(state,e.getPlayer(),e.getHand());
    }
    @EventHandler(ignoreCancelled=true) public void attack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent e){var key=e.getAttacked().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var state=key==null?null:loaded.get(key);if(state==null)return;e.setCancelled(true);var event=new BlockBreakEvent(state.block,e.getPlayer());Bukkit.getPluginManager().callEvent(event);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explode(BlockExplodeEvent e){explosion(e.blockList());}
    private void explosion(List<Block> blocks){for(var iterator=blocks.iterator();iterator.hasNext();){var state=loaded.get(pos(iterator.next()));if(state!=null){iterator.remove();destroy(state,true);}}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void flow(BlockFromToEvent e){var state=loaded.get(pos(e.getToBlock()));if(state!=null)destroy(state,true);}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void piston(BlockPistonExtendEvent e){Set<Block> targets=new HashSet<>();targets.add(e.getBlock().getRelative(e.getDirection()));for(var block:e.getBlocks()){targets.add(block);targets.add(block.getRelative(e.getDirection()));}for(var block:targets){var state=loaded.get(pos(block));if(state!=null)destroy(state,true);}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent e){var state=loaded.get(pos(e.getBlock()));if(state!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),state.original.asOne(),e.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent e){var owner=e.getEntity().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var state=owner==null?null:loaded.get(owner);if(state!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),state.original.asOne(),e.getTargetSlot());}}
    @EventHandler public void loaded(ChunkLoadEvent e){load(e.getChunk());}
    @EventHandler public void entitiesLoaded(EntitiesLoadEvent e){for(var entity:e.getEntities()){
        var key=entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var state=key==null?null:loaded.get(key);
        if(state!=null&&!entity.getUniqueId().equals(state.display)&&!entity.getUniqueId().equals(state.interaction))entity.remove();
    }}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void unloaded(ChunkUnloadEvent e){for(var state:List.copyOf(loaded.values()))if(state.block.getChunk().equals(e.getChunk())){save(state);plugin.comparatorSources().remove(state.block);loaded.remove(pos(state.block));}}
}
