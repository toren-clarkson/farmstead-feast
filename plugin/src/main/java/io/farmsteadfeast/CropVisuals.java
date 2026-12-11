package io.farmsteadfeast;

import com.destroystokyo.paper.event.entity.EntityAddToWorldEvent;
import com.destroystokyo.paper.event.entity.EntityRemoveFromWorldEvent;
import io.netty.channel.*;
import net.minecraft.core.BlockPos;
import net.minecraft.network.protocol.game.*;
import net.minecraft.world.level.block.Blocks;
import org.bukkit.*;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.BlockGrowEvent;
import org.bukkit.event.player.*;
import org.bukkit.plugin.java.JavaPlugin;
import java.util.*;

/** Hide only the growth-sensor stems owned by CNK custom crops.
 * Actual vanilla stems, server random ticks, crop age and harvest mechanics
 * remain untouched. No global stem texture replacement.
 */
final class CropVisuals implements Listener {
    private static final String HANDLER="farmstead_feast_crop_visuals";
    private final JavaPlugin plugin;
    private final Map<UUID,Tracked> crops=new HashMap<>();
    private final Map<UUID,Tracked> upperPlants=new HashMap<>();
    private final Map<UUID,View> views=new HashMap<>();
    private final Map<UUID,net.minecraft.world.level.block.state.BlockState> collisionStates=new HashMap<>();
    private volatile Map<Tracked,net.minecraft.world.level.block.state.BlockState> collisionSnapshot=Map.of();
    private volatile Map<UUID,Map<Long,Set<BlockPos>>> snapshot=Map.of();
    private volatile Set<Tracked> waterSensors=Set.of();
    private volatile Set<Tracked> ropeSensors=Set.of();
    private final Set<UUID> climbing=new HashSet<>();
    private record Tracked(UUID world,BlockPos pos) {}
    private final Set<UUID> underwater=new HashSet<>();
    private final class View extends ChannelOutboundHandlerAdapter {
        volatile UUID world;
        View(UUID w){world=w;}
        @Override public void write(ChannelHandlerContext ctx,Object packet,ChannelPromise promise)throws Exception{
            Map<Long,Set<BlockPos>> chunks=snapshot.getOrDefault(world,Map.of());
            if(packet instanceof ClientboundBlockUpdatePacket p&&hidden(chunks,p.getPos())&&sensor(p.getBlockState())){
                super.write(ctx,masked(world,p.getPos()),promise);return;
            }
            super.write(ctx,packet,promise);
            // Send mask packets immediately after the source packet, before its
            // flush. Never touch world/entity APIs from the network thread.
            if(packet instanceof ClientboundLevelChunkWithLightPacket p){
                for(BlockPos at:chunks.getOrDefault(chunk(p.x(),p.z()),Set.of()))ctx.write(masked(world,at),ctx.voidPromise());
            }else if(packet instanceof ClientboundSectionBlocksUpdatePacket p){
                p.runUpdates((at,state)->{if(hidden(chunks,at)&&sensor(state))ctx.write(masked(world,at),ctx.voidPromise());});
            }
        }
    }
    CropVisuals(JavaPlugin p){plugin=p;}
    private static long chunk(int x,int z){return ((long)x&0xffffffffL)|((long)z<<32);}
    private ClientboundBlockUpdatePacket masked(UUID world,BlockPos pos){return new ClientboundBlockUpdatePacket(pos,collisionSnapshot.getOrDefault(new Tracked(world,pos),waterSensors.contains(new Tracked(world,pos))?Blocks.WATER.defaultBlockState():ropeSensors.contains(new Tracked(world,pos))?Blocks.VINE.defaultBlockState():Blocks.AIR.defaultBlockState()));}
    private static boolean hidden(Map<Long,Set<BlockPos>> chunks,BlockPos p){return chunks.getOrDefault(chunk(p.getX()>>4,p.getZ()>>4),Set.of()).contains(p);}
    private static ClientboundBlockUpdatePacket mask(BlockPos p){return mask(p,false);}
    private static ClientboundBlockUpdatePacket mask(BlockPos p,boolean water){return new ClientboundBlockUpdatePacket(p,(water?Blocks.WATER:Blocks.AIR).defaultBlockState());}
    private static ClientboundBlockUpdatePacket mask(BlockPos p,boolean water,boolean rope){return rope?new ClientboundBlockUpdatePacket(p,Blocks.VINE.defaultBlockState()):mask(p,water);}
    private static org.bukkit.block.data.BlockData visual(Material type){return (type==Material.MANGROVE_PROPAGULE?Material.WATER:Material.AIR).createBlockData();}
    void start(){
        for(World w:Bukkit.getWorlds())for(Chunk c:w.getLoadedChunks())for(Entity e:c.getEntities())track(e);
        for(Player p:Bukkit.getOnlinePlayers())install(p);
    }
    private void publish(){
        var collision=new HashMap<Tracked,net.minecraft.world.level.block.state.BlockState>();collisionStates.forEach((id,state)->{if(crops.containsKey(id))collision.put(crops.get(id),state);if(upperPlants.containsKey(id)&&state.is(Blocks.BARRIER))collision.put(upperPlants.get(id),Blocks.PETRIFIED_OAK_SLAB.defaultBlockState());});collisionSnapshot=Map.copyOf(collision);
        Set<Tracked> ropes=new HashSet<>();for(UUID id:climbing)if(crops.containsKey(id))ropes.add(crops.get(id));ropeSensors=Set.copyOf(ropes);
        Set<Tracked> water=new HashSet<>();for(UUID id:underwater)if(crops.containsKey(id))water.add(crops.get(id));waterSensors=Set.copyOf(water);
        Map<UUID,Map<Long,Set<BlockPos>>> mutable=new HashMap<>();
        for(Tracked t:tracked())mutable.computeIfAbsent(t.world(),k->new HashMap<>()).computeIfAbsent(chunk(t.pos().getX()>>4,t.pos().getZ()>>4),k->new HashSet<>()).add(t.pos());
        Map<UUID,Map<Long,Set<BlockPos>>> result=new HashMap<>();
        mutable.forEach((world,chunks)->{Map<Long,Set<BlockPos>> copy=new HashMap<>();chunks.forEach((c,positions)->copy.put(c,Set.copyOf(positions)));result.put(world,Map.copyOf(copy));});snapshot=Map.copyOf(result);
    }
    private Collection<Tracked> tracked(){var result=new ArrayList<>(crops.values());result.addAll(upperPlants.values());return result;}
    private static boolean sensor(net.minecraft.world.level.block.state.BlockState state){
        return state.isAir()||state.is(Blocks.VINE)||state.is(Blocks.LADDER)||state.is(Blocks.OAK_FENCE)||state.is(Blocks.OAK_FENCE_GATE)||state.is(Blocks.STONE_SLAB)||state.is(Blocks.CHEST)||state.is(Blocks.PUMPKIN_STEM)||state.is(Blocks.MELON_STEM)||state.is(Blocks.ATTACHED_PUMPKIN_STEM)||state.is(Blocks.ATTACHED_MELON_STEM)||state.is(Blocks.WHEAT)||state.is(Blocks.MANGROVE_PROPAGULE)||state.is(Blocks.BROWN_MUSHROOM)||state.is(Blocks.RED_MUSHROOM)||state.is(Blocks.POPPY)||state.is(Blocks.DEAD_BUSH)||state.is(Blocks.SMALL_DRIPLEAF);
    }
    private boolean ownedSensor(Entity e,Material type){
        Set<String> tags=e.getScoreboardTags();if(tags.contains("farmstead_feast.hidden_backing")&&Set.of(Material.CHEST,Material.VINE,Material.LADDER,Material.OAK_FENCE,Material.OAK_FENCE_GATE,Material.STONE_SLAB).contains(type))return true;if(tags.contains("farmstead_feast.hidden_plant")&&Set.of(Material.BROWN_MUSHROOM,Material.RED_MUSHROOM,Material.POPPY,Material.DEAD_BUSH,Material.SMALL_DRIPLEAF).contains(type))return true;if(!tags.contains("cnk.crop"))return false;
        return (tags.contains("cnk.base_pumpkin")&&(type==Material.PUMPKIN_STEM||type==Material.MELON_STEM||type==Material.ATTACHED_PUMPKIN_STEM||type==Material.ATTACHED_MELON_STEM))||
            (tags.contains("cnk.base_wheat")&&type==Material.WHEAT)||(tags.contains("cnk.base_propagule")&&type==Material.MANGROVE_PROPAGULE);
    }
    void track(Entity e){
        if(!(e instanceof ItemDisplay))return;
        Location l=e.getLocation();if(!ownedSensor(e,l.getBlock().getType()))return;
        Tracked t=new Tracked(l.getWorld().getUID(),new BlockPos(l.getBlockX(),l.getBlockY(),l.getBlockZ()));
        boolean rice=e.getScoreboardTags().contains("farmstead_feast.hidden_plant")&&l.getBlock().getType()==Material.SMALL_DRIPLEAF;
        var data=l.getBlock().getBlockData();var collision=data.getMaterial()==Material.CHEST||data.getMaterial()==Material.OAK_FENCE?Blocks.BARRIER.defaultBlockState():data instanceof org.bukkit.block.data.type.Gate gate?(gate.isOpen()?Blocks.AIR:Blocks.BARRIER).defaultBlockState():data.getMaterial()==Material.STONE_SLAB?Blocks.PETRIFIED_OAK_SLAB.defaultBlockState().setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.SLAB_TYPE,((org.bukkit.craftbukkit.block.data.CraftBlockData)data).getState().getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.SLAB_TYPE)).setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED,((org.bukkit.block.data.Waterlogged)data).isWaterlogged()):null;
        var oldCollision=collision==null?collisionStates.remove(e.getUniqueId()):collisionStates.put(e.getUniqueId(),collision);
        boolean fence=(data.getMaterial()==Material.OAK_FENCE||(data instanceof org.bukkit.block.data.type.Gate gate&&!gate.isOpen()))&&l.getBlock().getRelative(org.bukkit.block.BlockFace.UP).isEmpty();
        Tracked upper=rice||fence?new Tracked(t.world(),t.pos().above()):null;Tracked oldUpper=upper==null?upperPlants.remove(e.getUniqueId()):upperPlants.put(e.getUniqueId(),upper);
        boolean water=l.getBlock().getType()==Material.MANGROVE_PROPAGULE||rice||(e.getScoreboardTags().contains("farmstead_feast.hidden_backing")&&l.getBlock().getBlockData() instanceof org.bukkit.block.data.Waterlogged wet&&wet.isWaterlogged());
        boolean oldWater=underwater.contains(e.getUniqueId()),oldRope=climbing.contains(e.getUniqueId());boolean rope=e.getScoreboardTags().contains("farmstead_feast.rope_backing");
        if(water)underwater.add(e.getUniqueId());else underwater.remove(e.getUniqueId());if(rope)climbing.add(e.getUniqueId());else climbing.remove(e.getUniqueId());
        if(t.equals(crops.put(e.getUniqueId(),t))&&Objects.equals(upper,oldUpper)&&Objects.equals(collision,oldCollision)&&water==oldWater&&rope==oldRope)return;publish();
        for(Player p:l.getWorld().getPlayers())if(p.isChunkSent(chunk(l.getBlockX()>>4,l.getBlockZ()>>4))){p.sendBlockChange(l,org.bukkit.craftbukkit.block.data.CraftBlockData.createData(masked(t.world(),t.pos()).getBlockState()));if(upper!=null)p.sendBlockChange(l.clone().add(0,1,0),org.bukkit.craftbukkit.block.data.CraftBlockData.createData(masked(upper.world(),upper.pos()).getBlockState()));else if(oldUpper!=null){var previous=l.getWorld().getBlockAt(oldUpper.pos().getX(),oldUpper.pos().getY(),oldUpper.pos().getZ());p.sendBlockChange(previous.getLocation(),previous.getBlockData());}}
    }
    private void install(Player p){
        View v=new View(p.getWorld().getUID());views.put(p.getUniqueId(),v);
        Channel channel=((CraftPlayer)p).getHandle().connection.connection.channel;
        channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);channel.pipeline().addBefore("packet_handler",HANDLER,v);});
        for(Tracked t:tracked())if(t.world().equals(p.getWorld().getUID())&&p.isChunkSent(chunk(t.pos().getX()>>4,t.pos().getZ()>>4)))p.sendBlockChange(new Location(p.getWorld(),t.pos().getX(),t.pos().getY(),t.pos().getZ()),org.bukkit.craftbukkit.block.data.CraftBlockData.createData(masked(t.world(),t.pos()).getBlockState()));
    }
    @EventHandler public void added(EntityAddToWorldEvent e){if(e.getEntity() instanceof ItemDisplay)Bukkit.getScheduler().runTask(plugin,()->{if(e.getEntity().isValid())track(e.getEntity());});}
    @EventHandler public void removed(EntityRemoveFromWorldEvent e){
        collisionStates.remove(e.getEntity().getUniqueId());
        var upper=upperPlants.remove(e.getEntity().getUniqueId());climbing.remove(e.getEntity().getUniqueId());underwater.remove(e.getEntity().getUniqueId());Tracked old=crops.remove(e.getEntity().getUniqueId());if(old==null&&upper==null)return;
        // Publish first so our outbound filter cannot rewrite restoration into the old collider.
        publish();for(var at:new Tracked[]{old,upper})if(at!=null){World w=Bukkit.getWorld(at.world());if(w==null||!w.isChunkLoaded(at.pos().getX()>>4,at.pos().getZ()>>4))continue;var state=((org.bukkit.craftbukkit.CraftWorld)w).getHandle().getBlockStateIfLoaded(at.pos());if(state==null)continue;
            for(Player p:w.getPlayers())if(p.isChunkSent(chunk(at.pos().getX()>>4,at.pos().getZ()>>4)))((CraftPlayer)p).getHandle().connection.send(new ClientboundBlockUpdatePacket(at.pos(),state));
        }
    }
    private boolean owned(org.bukkit.block.Block block){
        var at=new BlockPos(block.getX(),block.getY(),block.getZ());
        return hidden(snapshot.getOrDefault(block.getWorld().getUID(),Map.of()),at);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void preventTree(org.bukkit.event.world.StructureGrowEvent event){
        if(owned(event.getLocation().getBlock()))event.setCancelled(true);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void preventFruit(BlockGrowEvent event){
        Material next=event.getNewState().getType();
        if((next==Material.ATTACHED_PUMPKIN_STEM||next==Material.ATTACHED_MELON_STEM)&&owned(event.getBlock())){event.setCancelled(true);return;}
        if(next!=Material.PUMPKIN&&next!=Material.MELON)return;
        for(var face:List.of(org.bukkit.block.BlockFace.NORTH,org.bukkit.block.BlockFace.SOUTH,org.bukkit.block.BlockFace.EAST,org.bukkit.block.BlockFace.WEST)){
            var stem=event.getBlock().getRelative(face);
            if(owned(stem)&&((next==Material.PUMPKIN&&stem.getType()==Material.PUMPKIN_STEM)||(next==Material.MELON&&stem.getType()==Material.MELON_STEM))){event.setCancelled(true);return;}
        }
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void grows(BlockGrowEvent e){
        if(!Set.of(Material.PUMPKIN_STEM,Material.MELON_STEM,Material.WHEAT,Material.MANGROVE_PROPAGULE).contains(e.getBlock().getType()))return;
        // Covers tags set after entity creation and existing crops after reload.
        for(Entity entity:e.getBlock().getWorld().getNearbyEntities(e.getBlock().getLocation().add(.5,.25,.5),.1,.5,.1))track(entity);
    }
    @EventHandler public void joined(PlayerJoinEvent e){install(e.getPlayer());}
    @EventHandler public void world(PlayerChangedWorldEvent e){View v=views.get(e.getPlayer().getUniqueId());if(v!=null)v.world=e.getPlayer().getWorld().getUID();}
    @EventHandler public void quit(PlayerQuitEvent e){views.remove(e.getPlayer().getUniqueId());}
    void close(){
        snapshot=Map.of();waterSensors=Set.of();
        for(Player p:Bukkit.getOnlinePlayers()){
            Channel channel=((CraftPlayer)p).getHandle().connection.connection.channel;
            channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);});
            for(Tracked t:tracked())if(t.world().equals(p.getWorld().getUID())&&p.isChunkSent(chunk(t.pos().getX()>>4,t.pos().getZ()>>4))){
                Location l=new Location(p.getWorld(),t.pos().getX(),t.pos().getY(),t.pos().getZ());p.sendBlockChange(l,l.getBlock().getBlockData());
            }
        }
        crops.clear();upperPlants.clear();views.clear();underwater.clear();collisionStates.clear();collisionSnapshot=Map.of();
    }
}
