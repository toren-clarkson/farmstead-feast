package io.farmsteadfeast;

import net.minecraft.core.component.DataComponents;
import net.minecraft.network.protocol.game.ClientboundSetPlayerInventoryPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.component.CustomModelData;
import org.bukkit.*;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.player.PlayerQuitEvent;
import io.papermc.paper.event.player.PlayerArmSwingEvent;
import java.util.*;

/** Visual copies travel only to the client; cooking and real tool damage stay authoritative. */
final class PanFeedback implements Listener {
    private final Map<UUID,Visual> active=new HashMap<>();
    private static final class Visual {int slot,bar=-1,frame=-1,flip=-100;}
    void start(FarmsteadFeast plugin){
        Bukkit.getPluginManager().registerEvents(this,plugin);
        Bukkit.getScheduler().runTaskTimer(plugin,()->{for(var p:Bukkit.getOnlinePlayers())tick(p);},1,1);
    }
    private int score(String name,String holder){var objective=Bukkit.getScoreboardManager().getMainScoreboard().getObjective(name);return objective==null?0:objective.getScore(holder).getScore();}
    private void restore(Player p){
        var old=active.remove(p.getUniqueId());if(old==null)return;
        ((CraftPlayer)p).getHandle().connection.send(new ClientboundSetPlayerInventoryPacket(old.slot,CraftItemStack.asNMSCopy(p.getInventory().getItem(old.slot))));
    }
    void close(){for(var p:Bukkit.getOnlinePlayers())restore(p);}
    private void tick(Player p){
        var handle=((CraftPlayer)p).getHandle();
        if(!handle.isUsingItem()){restore(p);return;}
        var item=handle.getUseItem();var custom=item.get(DataComponents.CUSTOM_DATA);
        if(custom==null||!custom.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("pan",false)){restore(p);return;}
        if(score("ff.pan_done",p.getName())==1){handle.stopUsingItem();restore(p);return;}
        // CNK mirrors the authoritative session progress; Paper omits markers from entity queries.
        int total=score("ff.pan_total",p.getName()),time=score("ff.pan_time",p.getName());
        if(total<=0||time<0){restore(p);return;}
        int slot=handle.getUsedItemHand()==net.minecraft.world.InteractionHand.MAIN_HAND?p.getInventory().getHeldItemSlot():40;
        var visual=active.get(p.getUniqueId());if(visual!=null&&visual.slot!=slot){restore(p);visual=null;}
        if(visual==null){visual=new Visual();visual.slot=slot;active.put(p.getUniqueId(),visual);}
        int bar=Math.max(0,Math.min(13,Math.round(13f*time/total)));
        int elapsed=Bukkit.getCurrentTick()-visual.flip;int frame=elapsed>=0&&elapsed<=12?elapsed:0;
        if(bar!=visual.bar||frame!=visual.frame){
            var copy=item.copy();copy.set(DataComponents.ITEM_MODEL,Identifier.parse("farmstead_feast:pan_feedback"));
            copy.set(DataComponents.CUSTOM_MODEL_DATA,new CustomModelData(List.of((float)bar,(float)frame),List.of(),List.of(),List.of()));copy.set(DataComponents.DAMAGE,0);
            handle.connection.send(new ClientboundSetPlayerInventoryPacket(slot,copy));visual.bar=bar;visual.frame=frame;
        }
        // FD SkilletItem.onUseTick: 1/50 chance, volume .4, pitch .9..1.1.
        if(elapsed==4)p.playSound(p.getLocation(),"farmstead_feast:block.skillet.add_food",SoundCategory.PLAYERS,.4f,1);

    }
    @EventHandler(ignoreCancelled=true) public void flip(PlayerArmSwingEvent e){
        var visual=active.get(e.getPlayer().getUniqueId());if(visual==null)return;
        int now=Bukkit.getCurrentTick();if(now-visual.flip>12)visual.flip=now;
    }
    @EventHandler public void quit(PlayerQuitEvent e){active.remove(e.getPlayer().getUniqueId());}
}
