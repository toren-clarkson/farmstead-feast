package io.farmsteadfeast;

import net.minecraft.core.component.DataComponents;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.block.Action;
import org.bukkit.event.player.*;
import org.bukkit.inventory.ItemStack;
import java.util.*;

/** Feed native right-clicks into the original CNK book/discovery functions. */
final class BookInteractions implements Listener {
    private final Map<UUID,Integer> opened=new HashMap<>();
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false)
    public void use(PlayerInteractEvent e){
        if(e.getAction()!=Action.RIGHT_CLICK_AIR&&e.getAction()!=Action.RIGHT_CLICK_BLOCK)return;
        if(e.useItemInHand()==Event.Result.DENY)return;
        ItemStack stack=e.getItem();if(stack==null||stack.isEmpty())return;
        var data=CraftItemStack.asNMSCopy(stack).get(DataComponents.CUSTOM_DATA);
        if(data==null)return;var cnk=data.copyTag().getCompoundOrEmpty("cnk");
        String book=cnk.getBooleanOr("cookbook",false)?"cookbook":cnk.getBooleanOr("distiller_book",false)?"distiller_book":cnk.getBooleanOr("foodie_book",false)?"foodie_book":null;
        if(book==null)return;
        // Stop native written-book content/cooldown handling. CNK owns the UI.
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);
        int now=Bukkit.getCurrentTick();UUID id=e.getPlayer().getUniqueId();
        Integer last=opened.get(id);if(last!=null&&now-last<3)return;opened.put(id,now);
        // Use the clicked hand's book now; a delayed equipment predicate can select another book.
        QuietCommands.run("execute as "+id+" at @s run function cnk:"+book+"/open");
    }
    @EventHandler public void quit(PlayerQuitEvent e){opened.remove(e.getPlayer().getUniqueId());}
}
