package io.farmsteadfeast;

import io.netty.channel.*;
import net.minecraft.network.protocol.game.ServerboundPickItemFromEntityPacket;
import org.bukkit.*;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.player.*;
import org.bukkit.inventory.ItemStack;

/** Paper skips the pick event entirely when a native Interaction has no pick result. */
final class EntityPicks implements Listener {
    private static final String HANDLER="farmstead_feast_entity_picks";
    private final FarmsteadFeast plugin;
    EntityPicks(FarmsteadFeast plugin){this.plugin=plugin;}
    void start(){for(var player:Bukkit.getOnlinePlayers())install(player);}
    private void install(Player player){
        var channel=((CraftPlayer)player).getHandle().connection.connection.channel;
        channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);channel.pipeline().addBefore("packet_handler",HANDLER,new ChannelInboundHandlerAdapter(){
            @Override public void channelRead(ChannelHandlerContext ctx,Object message)throws Exception{
                if(message instanceof ServerboundPickItemFromEntityPacket packet&&plugin.isEnabled())Bukkit.getScheduler().runTask(plugin,()->pick(player,packet));
                super.channelRead(ctx,message);
            }
        });});
    }
    static void pick(Player player,ServerboundPickItemFromEntityPacket packet){
        if(!player.isOnline())return;var nativePlayer=((CraftPlayer)player).getHandle();var target=nativePlayer.level().getEntityOrPart(packet.id());
        if(target==null||!nativePlayer.isWithinEntityInteractionRange(target,3)||!(target.getBukkitEntity() instanceof Interaction interaction))return;
        var existing=target.getPickResult();if(existing!=null&&!existing.isEmpty())return;
        var owner=interaction.getVehicle()==null?interaction:interaction.getVehicle();
        boolean owned=owner.getScoreboardTags().contains("cnk.cutting_board")||owner.getScoreboardTags().contains("farmstead_feast.pan")||interaction.getPersistentDataContainer().getKeys().stream().anyMatch(k->k.getNamespace().equals("farmsteadfeast"));
        if(!owned)return;
        var event=new io.papermc.paper.event.player.PlayerPickEntityEvent(player,interaction,new ItemStack(Material.AIR),packet.includeData(),nativePlayer.getInventory().getSuitableHotbarSlot(),-1);
        Bukkit.getPluginManager().callEvent(event);
        if(!event.isCancelled()&&!event.getItem().isEmpty())Crates.pickItem(player,event.getItem(),event.getTargetSlot());
    }
    @EventHandler public void joined(PlayerJoinEvent event){install(event.getPlayer());}
    @EventHandler public void quit(PlayerQuitEvent event){remove(event.getPlayer());}
    private void remove(Player player){var channel=((CraftPlayer)player).getHandle().connection.connection.channel;channel.eventLoop().execute(()->{if(channel.pipeline().get(HANDLER)!=null)channel.pipeline().remove(HANDLER);});}
    void close(){for(var player:Bukkit.getOnlinePlayers())remove(player);}
}
