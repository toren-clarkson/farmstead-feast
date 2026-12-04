package io.farmsteadfeast;

import io.papermc.paper.event.block.PlayerShearBlockEvent;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.stats.Stats;
import org.bukkit.*;
import org.bukkit.block.data.type.Cake;
import org.bukkit.block.data.Directional;
import org.bukkit.craftbukkit.entity.CraftLivingEntity;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityKnockbackEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.util.Vector;
import java.util.List;

/** Source knife actions extend the canonical CNK tools without replacing their stats. */
final class KnifeInteractions implements Listener {
    private final FarmsteadFeast plugin;
    KnifeInteractions(FarmsteadFeast plugin){this.plugin=plugin;}
    static boolean knife(ItemStack stack){
        if(stack==null||stack.isEmpty())return false;
        var data=CraftItemStack.asNMSCopy(stack).get(DataComponents.CUSTOM_DATA);
        return data!=null&&data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("knife",false);
    }
    @EventHandler(priority=EventPriority.HIGHEST) public void use(PlayerInteractEvent event){
        if(event.getAction()!=Action.RIGHT_CLICK_BLOCK||event.useInteractedBlock()==Event.Result.DENY||event.useItemInHand()==Event.Result.DENY||!knife(event.getItem()))return;
        var block=event.getClickedBlock();var type=block.getType();boolean pumpkin=type==Material.PUMPKIN;
        boolean candle=type.name().endsWith("CANDLE_CAKE");if(!pumpkin&&!candle&&type!=Material.CAKE)return;
        var player=event.getPlayer();var nativePlayer=((CraftPlayer)player).getHandle();
        var hand=event.getHand()==org.bukkit.inventory.EquipmentSlot.HAND?net.minecraft.world.InteractionHand.MAIN_HAND:net.minecraft.world.InteractionHand.OFF_HAND;
        var held=nativePlayer.getItemInHand(hand);var pos=new BlockPos(block.getX(),block.getY(),block.getZ());
        if(player.getGameMode()==GameMode.SPECTATOR||!nativePlayer.mayUseItemAt(pos,net.minecraft.core.Direction.valueOf(event.getBlockFace().name()),held)||nativePlayer.level().getServer().isUnderSpawnProtection((net.minecraft.server.level.ServerLevel)nativePlayer.level(),pos,nativePlayer))return;
        event.setUseInteractedBlock(Event.Result.DENY);event.setUseItemInHand(Event.Result.DENY);
        if(pumpkin){
            var protection=new PlayerShearBlockEvent(player,block,event.getItem(),event.getHand(),List.of(new ItemStack(Material.PUMPKIN_SEEDS,4)));
            if(!protection.callEvent())return;
            var face=event.getBlockFace();if(face==org.bukkit.block.BlockFace.UP||face==org.bukkit.block.BlockFace.DOWN)face=player.getFacing().getOppositeFace();
            var data=(Directional)Material.CARVED_PUMPKIN.createBlockData();data.setFacing(face);block.setBlockData(data,true);
            for(var drop:protection.getDrops()){
                var item=block.getWorld().dropItem(block.getLocation().add(.5+face.getModX()*.65,.1,.5+face.getModZ()*.65),drop);
                item.setVelocity(new Vector(.05*face.getModX()+Math.random()*.02,.05,.05*face.getModZ()+Math.random()*.02));
            }
            block.getWorld().playSound(block.getLocation(),Sound.BLOCK_PUMPKIN_CARVE,1,1);
            held.hurtAndBreak(1,nativePlayer,hand.asEquipmentSlot());
        }else{
            var protection=new BlockBreakEvent(block,player);if(!protection.callEvent())return;
            int bites=candle?0:((Cake)block.getBlockData()).getBites();var drops=candle?block.getDrops(event.getItem(),player):List.<ItemStack>of();
            if(bites==6)block.setType(Material.AIR,true);else{var data=(Cake)Material.CAKE.createBlockData();data.setBites(bites+1);block.setBlockData(data,true);}
            for(var drop:drops)block.getWorld().dropItem(block.getLocation().add(.5,.2,.5),drop);
            var slice=block.getWorld().dropItem(block.getLocation().add(bites*.1,.2,.5),plugin.item("farmstead_feast:cake_slice"));slice.setVelocity(new Vector(-.05,0,0));
            block.getWorld().playSound(block.getLocation(),"farmstead_feast:block.food.slice",SoundCategory.PLAYERS,.8f,.8f);
        }
        nativePlayer.awardStat(Stats.ITEM_USED.get(held.getItem()));
        if(hand==net.minecraft.world.InteractionHand.MAIN_HAND)player.swingMainHand();else player.swingOffHand();
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void knockback(EntityKnockbackEvent event){
        var victim=((CraftLivingEntity)event.getEntity()).getHandle();var attacker=victim.getKillCredit();
        if(attacker==null||!knife(CraftItemStack.asBukkitMirror(attacker.getMainHandItem()))||event.getForce()<=0)return;
        double reduction=Math.min(event.getForce(),.1*(1-victim.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE)));
        var velocity=event.getEntity().getVelocity();var direction=event.getKnockback().add(velocity.clone().multiply(.5)).setY(0);
        if(direction.lengthSquared()==0)return;
        var change=direction.normalize().multiply(-reduction);
        if(victim.onGround())change.setY(Math.min(.4,velocity.getY()/2+event.getForce()-reduction)-Math.min(.4,velocity.getY()/2+event.getForce()));
        event.setFinalKnockback(event.getFinalKnockback().add(change));
    }
}
