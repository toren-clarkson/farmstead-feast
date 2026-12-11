package io.farmsteadfeast;

import com.google.gson.*;
import io.papermc.paper.datacomponent.DataComponentTypes;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.component.UseRemainder;
import org.bukkit.*;
import org.bukkit.block.*;
import org.bukkit.block.data.Lightable;
import org.bukkit.block.data.type.Hopper;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.*;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.inventory.*;
import org.bukkit.event.player.*;
import org.bukkit.event.world.*;
import org.bukkit.inventory.*;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.util.Transformation;
import org.joml.Vector3f;
import org.joml.Quaternionf;
import java.util.*;

/** Six FD ingredient slots, internal meal buffer, container and served output.
 * The native invisible head owns block placement/protection and persistence;
 * CNK-style display/interaction entities supply the unmodified FD geometry.
 */
final class CampOvens implements Listener {
    static final int[] INPUT={1,2,3,10,11,12};
    static final int MEAL=7,CONTAINER=23,OUTPUT=25;
    private final FarmsteadFeast plugin;
    private final NamespacedKey stateKey,ownerKey,mealKey,containerKey;
    private final Map<String,Oven> loaded=new HashMap<>();
    private final List<Recipe> recipes=new ArrayList<>();
    private int clock;
    private final boolean fermenting;
    private final String stationId;
    private static final int SECONDARY=24;
    private record Saved(ItemStack[] items,ItemStack original,String container,int progress,double xp,Map<String,Integer> used,boolean handle,UUID display,UUID interaction,JsonArray encoded,JsonElement encodedOriginal) {}
    private record Recipe(String id,List<Set<String>> groups,ItemStack result,int count,int ticks,double xp,String container,boolean distinct,ItemStack secondary) {}
    private final class Oven implements InventoryHolder {
        final CampOvens runtime=CampOvens.this;
        final Block block;
        final Inventory inventory;
        ItemStack meal;
        String container;
        ItemStack original;
        int progress;
        int frame;
        double xp;
        final Map<String,Integer> usedRecipes=new LinkedHashMap<>();
        UUID display,interaction;
        ContainerEndpoint endpoint;
        boolean removed;
        boolean handle;
        Saved saved;
        Oven(Block b){block=b;inventory=Bukkit.createInventory(this,27,title(0));mask(this);}
        public Inventory getInventory(){return inventory;}
    }
    CampOvens(FarmsteadFeast p,JsonArray source){this(p,source,false);}
    CampOvens(FarmsteadFeast p,JsonArray source,boolean fermenting){
        this.fermenting=fermenting;stationId=fermenting?"fermenting_jar":"camp_oven";
        plugin=p;stateKey=key(stationId+"_state");ownerKey=key(stationId+"_owner");mealKey=key(stationId+"_meal");containerKey=key(stationId+"_container");
        for(var v:source){var r=v.getAsJsonObject();List<Set<String>> groups=new ArrayList<>();
            for(var a:r.getAsJsonArray("ingredient_groups")){Set<String> group=new HashSet<>();for(var id:a.getAsJsonArray())group.add(id.getAsString());groups.add(group);}
            String serving=r.get("serving_container").isJsonNull()?null:r.get("serving_container").getAsString();
            recipes.add(new Recipe(r.get("source_recipe").getAsString(),groups,p.makeStack(r.getAsJsonObject("stack")),r.get("quantity").getAsInt(),r.get("cooking_ticks").getAsInt(),r.get("experience").getAsDouble(),serving,r.get("distinct_slots").getAsBoolean(),r.has("secondary_stack")?p.makeStack(r.getAsJsonObject("secondary_stack")):null));
        }
    }
    static String containerId(String value){return value==null||value.isEmpty()?null:value.contains(":")?value:Material.valueOf(value).getKey().toString();}
    private NamespacedKey key(String value){return new NamespacedKey(plugin,value);}
    private Component title(int frame){
        if(fermenting)return Component.text("\ue800"+(char)(0xe810+Math.min(24,frame))+"\ue801").font(Key.key("farmstead_feast:fermenting_jar_gui")).color(net.kyori.adventure.text.format.NamedTextColor.WHITE).append(Component.translatable("block.farmstead_feast.fermenting_jar").font(Key.key("minecraft:default")).color(net.kyori.adventure.text.format.TextColor.color(0x404040)));
        return Component.text("\ue800"+(char)(0xe810+frame)+"\ue801").font(Key.key("farmstead_feast:camp_oven_gui")).color(net.kyori.adventure.text.format.NamedTextColor.WHITE)
            .append(Component.translatable("block.farmstead_feast.camp_oven").font(Key.key("minecraft:default")).color(net.kyori.adventure.text.format.TextColor.color(0x404040)));
    }
    private void render(Oven o,Player p){
        var handle=((org.bukkit.craftbukkit.entity.CraftPlayer)p).getHandle();var menu=handle.containerMenu;
        // Reopening a vanilla screen resets its drag state; never interrupt a carried stack.
        if(!menu.getCarried().isEmpty())return;
        handle.connection.send(new net.minecraft.network.protocol.game.ClientboundOpenScreenPacket(menu.containerId,menu.getType(),io.papermc.paper.adventure.PaperAdventure.asVanilla(title(o.frame))));
        menu.sendAllDataToRemote();
    }
    private String pos(Block b){return b.getWorld().getUID()+":"+b.getX()+":"+b.getY()+":"+b.getZ();}
    void start(){
        for(var player:Bukkit.getOnlinePlayers())repairInventory(player);
        for(World w:Bukkit.getWorlds())for(Chunk c:w.getLoadedChunks())load(c);
        Bukkit.getScheduler().runTaskTimer(plugin,()->{
            clock++;
            for(Oven o:List.copyOf(loaded.values())){
                if(o.removed||!o.block.getWorld().isChunkLoaded(o.block.getX()>>4,o.block.getZ()>>4))continue;
                if(o.block.getType()!=Material.PLAYER_HEAD){destroy(o,true);continue;}
                tick(o);
                // UI edits are persisted every tick too; a crash cannot leave a
                // minutes-old copy of removed/inserted items in block storage.
                save(o);
            }
        },1,1);
    }
    void close(){for(Oven o:List.copyOf(loaded.values())){for(var v:List.copyOf(o.inventory.getViewers()))v.closeInventory();save(o);plugin.comparatorSources().remove(o.block);if(o.endpoint!=null)o.endpoint.discard();}loaded.clear();}
    private void mask(Oven o){
        ItemStack filler=new ItemStack(Material.GRAY_STAINED_GLASS_PANE);
        var m=filler.getItemMeta();m.displayName(Component.empty());m.setHideTooltip(true);filler.setItemMeta(m);
        filler.setData(DataComponentTypes.ITEM_MODEL,Key.key("farmstead_feast:gui_empty"));
        Set<Integer> allowed=new HashSet<>();for(int i:INPUT)allowed.add(i);allowed.add(CONTAINER);allowed.add(OUTPUT);allowed.add(MEAL);if(fermenting)allowed.add(SECONDARY);
        for(int i=0;i<27;i++)if(!allowed.contains(i))o.inventory.setItem(i,filler);
    }
    private boolean input(int slot){for(int i:INPUT)if(i==slot)return true;return false;}
    private static boolean empty(ItemStack s){return s==null||s.isEmpty()||s.getAmount()<=0;}
    private ItemStack one(ItemStack s){ItemStack v=s.clone();v.setAmount(1);return v;}
    private boolean accepts(ItemStack s,Set<String> ids){for(String id:ids)if(plugin.isItem(s,id))return true;return false;}
    private boolean matches(Oven o,Recipe r){
        List<ItemStack> stacks=new ArrayList<>();for(int i:INPUT)if(!empty(o.inventory.getItem(i)))stacks.add(o.inventory.getItem(i));
        if(r.distinct())return SlotMatcher.matches(r.groups().size(),stacks.size(),(g,s)->accepts(stacks.get(s),r.groups().get(g)));
        // CNK consumes one of each distinct identity, regardless of repeated
        // identical stacks. Preserve its original category/type semantics.
        List<ItemStack> unique=new ArrayList<>();
        for(var s:stacks)if(unique.stream().noneMatch(t->sameIdentity(s,t)))unique.add(s);
        return SlotMatcher.matches(r.groups().size(),unique.size(),(g,s)->accepts(unique.get(s),r.groups().get(g)));
    }
    private boolean sameIdentity(ItemStack a,ItemStack b){return plugin.identity(a).equals(plugin.identity(b));}
    private boolean capacity(Oven o,Recipe r){return empty(o.meal)||(o.meal.isSimilar(r.result())&&o.meal.getAmount()+r.count()<=Math.max(64,r.result().getMaxStackSize()));}
    private boolean containerMatches(Oven o,Recipe r){var c=o.inventory.getItem(CONTAINER);return r.container()==null?empty(c):!empty(c)&&plugin.isItem(c,r.container());}
    private boolean secondaryFits(Oven o,Recipe r){var primary=o.inventory.getItem(OUTPUT);if(!empty(o.meal)||!empty(primary)&&(!primary.isSimilar(r.result())||primary.getAmount()+r.count()>primary.getMaxStackSize()))return false;var s=o.inventory.getItem(SECONDARY);return empty(r.secondary())||empty(s)||(s.isSimilar(r.secondary())&&s.getAmount()+r.secondary().getAmount()<=s.getMaxStackSize());}
    private void tick(Oven o){
        if(fermenting&&o.saved!=null){for(int i=0;i<6;i++)if(!Objects.equals(o.inventory.getItem(INPUT[i]),o.saved.items()[i])){o.progress=0;break;}if(!Objects.equals(o.inventory.getItem(CONTAINER),o.saved.items()[7]))o.progress=0;}
        Recipe chosen=null;
        if(hasInput(o)&&(fermenting||heated(o.block)))for(Recipe r:recipes)if(matches(o,r)&&(!fermenting?capacity(o,r):containerMatches(o,r))){chosen=r;break;}
        if(chosen==null)o.progress=fermenting?0:Math.max(0,o.progress-2);
        else if((!fermenting||(capacity(o,chosen)&&secondaryFits(o,chosen)))&&++o.progress>=chosen.ticks()){
            o.progress=0;Recipe r=chosen;
            if(empty(o.meal)){o.meal=r.result().clone();o.meal.setAmount(r.count());}else o.meal.setAmount(o.meal.getAmount()+r.count());
            o.container=fermenting?null:r.container();
            if(fermenting){
                if(r.container()!=null){var c=o.inventory.getItem(CONTAINER);c.subtract(1);o.inventory.setItem(CONTAINER,empty(c)?null:c);}
                if(!empty(r.secondary())){var secondary=o.inventory.getItem(SECONDARY);if(empty(secondary))secondary=r.secondary().clone();else secondary.add(r.secondary().getAmount());o.inventory.setItem(SECONDARY,secondary);}
            }
            o.xp+=r.xp();o.usedRecipes.merge(r.id(),1,Integer::sum);
            List<ItemStack> consumed=new ArrayList<>();
            for(int i:INPUT){ItemStack s=o.inventory.getItem(i);if(empty(s))continue;
                if(!r.distinct()&&consumed.stream().anyMatch(t->sameIdentity(t,s)))continue;
                consumed.add(one(s));
                if(plugin.pailLiquid(s,"milk")||plugin.pailLiquid(s,"water")){o.inventory.setItem(i,consumePail(s));continue;}
                if(!fermenting)drop(o,remainder(s));s.subtract(1);o.inventory.setItem(i,empty(s)?null:s);
            }
            if(clock%20==0)o.block.getWorld().playSound(o.block.getLocation(),"block.bubble_column.bubble_pop",SoundCategory.BLOCKS,.2f,1);
        }
        if(fermenting&&ready(o)&&clock%10==0)
            o.block.getWorld().spawnParticle(Particle.END_ROD,o.block.getLocation().add(.5,.38,.5),6,.09,.13,.09,0);
        if(fermenting&&!ready(o)&&chosen!=null&&o.progress>0&&capacity(o,chosen)&&secondaryFits(o,chosen)&&clock%20==0)
            o.block.getWorld().spawnParticle(Particle.COMPOSTER,o.block.getLocation().add(.5,.55,.5),2,.16,.18,.16,0);
        serve(o);o.inventory.setItem(MEAL,empty(o.meal)?null:o.meal.clone());
        int frame=(!fermenting&&heated(o.block)?25:0)+(chosen==null?0:Math.min(24,o.progress*24/chosen.ticks()));
        if(frame!=o.frame){o.frame=frame;for(var viewer:List.copyOf(o.inventory.getViewers()))render(o,(Player)viewer);}
        if(clock%10==0)entities(o);
    }
    private boolean hasInput(Oven o){for(int slot:INPUT)if(!empty(o.inventory.getItem(slot)))return true;return false;}
    private boolean ready(Oven o){return !empty(o.meal)||!empty(o.inventory.getItem(OUTPUT))||!empty(o.inventory.getItem(SECONDARY));}
    private ItemStack consumePail(ItemStack s){
        var n=CraftItemStack.asNMSCopy(s);var data=n.get(DataComponents.CUSTOM_DATA).copyTag();var cnk=data.getCompoundOrEmpty("cnk");var pail=cnk.getCompoundOrEmpty("pail");int remaining=pail.getIntOr("quantity",0)-1;
        if(remaining<=0)cnk.remove("pail");else{pail.putInt("quantity",remaining);cnk.put("pail",pail);}data.put("cnk",cnk);
        n.set(DataComponents.CUSTOM_DATA,net.minecraft.world.item.component.CustomData.of(data));
        var model=n.getOrDefault(DataComponents.CUSTOM_MODEL_DATA,net.minecraft.world.item.component.CustomModelData.EMPTY);
        n.set(DataComponents.CUSTOM_MODEL_DATA,new net.minecraft.world.item.component.CustomModelData(List.of((float)Math.max(0,remaining)),model.flags(),model.strings(),remaining<=0?List.of():model.colors()));
        return CraftItemStack.asBukkitCopy(n);
    }
    private ItemStack remainder(ItemStack s){
        var n=CraftItemStack.asNMSCopy(s);var vanilla=n.getItem().getCraftingRemainder();
        if(vanilla!=null)return CraftItemStack.asBukkitCopy(vanilla.create());
        UseRemainder r=n.get(DataComponents.USE_REMAINDER);
        return r==null?null:CraftItemStack.asBukkitCopy(r.convertInto().create());
    }
    private void serve(Oven o){
        if(empty(o.meal))return;
        ItemStack out=o.inventory.getItem(OUTPUT),c=o.inventory.getItem(CONTAINER);
        if(!empty(out)&&!out.isSimilar(o.meal))return;
        int count=Math.min(o.meal.getAmount(),o.meal.getMaxStackSize()-(empty(out)?0:out.getAmount()));
        if(o.container!=null){if(empty(c)||!plugin.isItem(c,o.container))return;count=Math.min(count,c.getAmount());}
        if(count<=0)return;
        if(empty(out)){out=o.meal.clone();out.setAmount(count);}else out.setAmount(out.getAmount()+count);
        o.inventory.setItem(OUTPUT,out);o.meal.subtract(count);if(empty(o.meal))o.meal=null;
        if(o.container!=null){c.subtract(count);o.inventory.setItem(CONTAINER,empty(c)?null:c);}
    }
    private boolean sourceHeat(Block b){
        Material t=b.getType();
        boolean heat=t==Material.MAGMA_BLOCK||t==Material.LAVA_CAULDRON||t==Material.LAVA||t==Material.CAMPFIRE||t==Material.SOUL_CAMPFIRE||t==Material.FIRE||t==Material.SOUL_FIRE;
        if(heat)return !(b.getBlockData() instanceof Lightable l)||l.isLit();
        for(Entity e:b.getWorld().getNearbyEntities(b.getLocation().add(.5,.5,.5),.6,.6,.6))if(e.getScoreboardTags().contains("cnk.stove"))return true;
        return false;
    }
    private boolean heated(Block b){Block below=b.getRelative(BlockFace.DOWN);return sourceHeat(below)||(below.getType()==Material.HOPPER&&sourceHeat(below.getRelative(BlockFace.DOWN)));}
    private void drop(Oven o,ItemStack s){if(!empty(s))o.block.getWorld().dropItem(o.block.getLocation().add(.5,.7,.5),s);}
    static int experience(double total){int whole=(int)Math.floor(total);return whole+(Math.random()<total-whole?1:0);}
    private int takeExperience(Oven o){
        int amount=0;double tracked=0;
        for(var recipe:recipes){int count=o.usedRecipes.getOrDefault(recipe.id(),0);double total=(float)(count*recipe.xp());tracked+=count*recipe.xp();amount+=experience(total);}
        // Preserve experience from ovens saved before per-recipe bookkeeping existed.
        double legacy=o.xp-tracked;if(legacy>1e-6)amount+=experience(legacy);
        o.xp=0;o.usedRecipes.clear();return amount;
    }
    private void effects(Oven o,Player player){
        int amount=takeExperience(o);if(amount>0)net.minecraft.world.entity.ExperienceOrb.award(((org.bukkit.craftbukkit.CraftWorld)player.getWorld()).getHandle(),((org.bukkit.craftbukkit.entity.CraftPlayer)player).getHandle().position(),amount);
    }
    private void entities(Oven o){
        if(o.endpoint==null||o.endpoint.isRemoved()){
            o.endpoint=new ContainerEndpoint(o.block.getLocation().add(.5,.5,.5)){
                @Override protected net.minecraft.world.Container contents(){return ((org.bukkit.craftbukkit.inventory.CraftInventory)o.inventory).getInventory();}
                @Override public void setChanged(){super.setChanged();CampOvens.this.save(o);}
                @Override public int[] getSlotsForFace(net.minecraft.core.Direction face){return face==net.minecraft.core.Direction.UP?INPUT:fermenting?new int[]{CONTAINER,OUTPUT,SECONDARY}:new int[]{CONTAINER,OUTPUT};}
                @Override public boolean canPlaceItemThroughFace(int slot,net.minecraft.world.item.ItemStack item,net.minecraft.core.Direction face){return !o.removed&&(face==net.minecraft.core.Direction.UP?input(slot):slot==CONTAINER);}
                @Override public boolean canTakeItemThroughFace(int slot,net.minecraft.world.item.ItemStack item,net.minecraft.core.Direction face){return !o.removed&&(face==net.minecraft.core.Direction.UP?input(slot):(slot==OUTPUT||(fermenting&&slot==SECONDARY)));}
            };
            ((org.bukkit.craftbukkit.CraftWorld)o.block.getWorld()).getHandle().addFreshEntity(o.endpoint);
        }
        signal(o);
        World w=o.block.getWorld();Location at=o.block.getLocation().add(.5,.3125,.5);
        Entity old=o.display==null?null:w.getEntity(o.display);
        if(!(old instanceof ItemDisplay)){
            ItemDisplay d=w.spawn(at,ItemDisplay.class,e->{
                ItemStack item=new ItemStack(Material.BARRIER);item.setData(DataComponentTypes.ITEM_MODEL,Key.key("farmstead_feast:"+stationId+"_block"));e.setItemStack(item);
                e.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.NONE);
                // Block model has 0..16 coordinates centered by the item renderer.
                e.setTransformation(new Transformation(new Vector3f(0,.1875f,0),new Quaternionf(),new Vector3f(1),new Quaternionf()));
                e.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(o.block));
            });o.display=d.getUniqueId();
        }
        var display=(ItemDisplay)w.getEntity(o.display);
        Block below=o.block.getRelative(BlockFace.DOWN);Material type=below.getType();
        boolean tray=!fermenting&&!o.handle&&(type==Material.CAMPFIRE||type==Material.SOUL_CAMPFIRE||type==Material.FIRE||type==Material.SOUL_FIRE||type==Material.LAVA);
        var item=CraftItemStack.asNMSCopy(display.getItemStack());
        var model=item.getOrDefault(DataComponents.CUSTOM_MODEL_DATA,net.minecraft.world.item.component.CustomModelData.EMPTY);
        var flags=o.handle?List.of(false,true):List.of(tray);
        if(!model.flags().equals(flags)){item.set(DataComponents.CUSTOM_MODEL_DATA,new net.minecraft.world.item.component.CustomModelData(List.of(),flags,List.of(),List.of()));display.setItemStack(CraftItemStack.asBukkitCopy(item));}
        if(fermenting)ingredients(o,display);
        old=o.interaction==null?null:w.getEntity(o.interaction);
        if(!(old instanceof Interaction)){
            Interaction i=w.spawn(o.block.getLocation().add(.5,0,.5),Interaction.class,e->{e.setInteractionWidth(fermenting?.59375f:1);e.setInteractionHeight(fermenting?.84375f:.625f);e.setResponsive(true);e.getPersistentDataContainer().set(ownerKey,PersistentDataType.STRING,pos(o.block));});o.interaction=i.getUniqueId();
        }
    }
    private void ingredients(Oven o,ItemDisplay root){
        var shown=root.getPassengers().stream().filter(e->e instanceof ItemDisplay).map(e->(ItemDisplay)e).toList();
        List<ItemStack> inputs=new ArrayList<>();for(int slot:INPUT)if(!empty(o.inventory.getItem(slot)))inputs.add(one(o.inventory.getItem(slot)));
        for(int i=0;i<Math.max(shown.size(),inputs.size());i++){
            if(i>=inputs.size()){shown.get(i).remove();continue;}
            var display=i<shown.size()?shown.get(i):o.block.getWorld().spawn(root.getLocation(),ItemDisplay.class);
            if(i>=shown.size()){
                display.setItemDisplayTransform(ItemDisplay.ItemDisplayTransform.FIXED);
                display.setTransformation(new Transformation(new Vector3f(0,-.1625f+.06f*i,0),new Quaternionf().rotationX((float)(Math.PI*1.5)).rotateZ((float)(i*2.4)),new Vector3f(.4f),new Quaternionf()));
                root.addPassenger(display);
            }
            if(!inputs.get(i).equals(display.getItemStack()))display.setItemStack(inputs.get(i));
            display.setBrightness(root.getBrightness());
        }
    }
    private void signal(Oven o){
        if(o.removed||!(o.block.getState(false) instanceof Skull)){plugin.comparatorSources().remove(o.block);return;}
        ItemStack[] stacks=new ItemStack[9];for(int i=0;i<6;i++)stacks[i]=o.inventory.getItem(INPUT[i]);stacks[6]=fermenting?o.inventory.getItem(SECONDARY):o.meal;stacks[7]=o.inventory.getItem(CONTAINER);stacks[8]=o.inventory.getItem(OUTPUT);plugin.comparatorSources().put(o.block,ComparatorSources.fullness(stacks));
    }
    private void save(Oven o){
        if(fermenting&&o.saved!=null){for(int i=0;i<6;i++)if(!Objects.equals(o.inventory.getItem(INPUT[i]),o.saved.items()[i])){o.progress=0;break;}if(!Objects.equals(o.inventory.getItem(CONTAINER),o.saved.items()[7]))o.progress=0;}
        ItemStack[] items=new ItemStack[fermenting?10:9];if(fermenting)items[9]=o.inventory.getItem(SECONDARY);for(int i=0;i<6;i++)items[i]=o.inventory.getItem(INPUT[i]);items[6]=o.meal;items[7]=o.inventory.getItem(CONTAINER);items[8]=o.inventory.getItem(OUTPUT);
        var previous=o.saved;boolean sameItems=previous!=null&&Arrays.equals(items,previous.items()),sameOriginal=previous!=null&&Objects.equals(o.original,previous.original());
        if(sameItems&&sameOriginal&&Objects.equals(o.container,previous.container())&&o.progress==previous.progress()&&o.xp==previous.xp()&&o.usedRecipes.equals(previous.used())&&o.handle==previous.handle()&&Objects.equals(o.display,previous.display())&&Objects.equals(o.interaction,previous.interaction()))return;
        signal(o);
        if(o.removed||!(o.block.getState() instanceof Skull state))return;
        JsonObject data=new JsonObject();JsonArray stacks=sameItems?previous.encoded():new JsonArray();if(!sameItems)for(var item:items)stacks.add(encode(item));var original=sameOriginal?previous.encodedOriginal():encode(o.original);
        data.add("items",stacks);data.add("original",original);data.addProperty("container",o.container==null?"":o.container);data.addProperty("progress",o.progress);data.addProperty("xp",o.xp);
        var used=new JsonObject();o.usedRecipes.forEach(used::addProperty);data.add("used_recipes",used);
        data.addProperty("handle",o.handle);
        if(o.display!=null)data.addProperty("display",o.display.toString());if(o.interaction!=null)data.addProperty("interaction",o.interaction.toString());
        state.getPersistentDataContainer().set(stateKey,PersistentDataType.STRING,data.toString());state.update(false,false);
        o.saved=new Saved(Arrays.stream(items).map(item->item==null?null:item.clone()).toArray(ItemStack[]::new),o.original==null?null:o.original.clone(),o.container,o.progress,o.xp,Map.copyOf(o.usedRecipes),o.handle,o.display,o.interaction,stacks,original);
    }
    private JsonElement encode(ItemStack s){return empty(s)?JsonNull.INSTANCE:new JsonPrimitive(Base64.getEncoder().encodeToString(s.serializeAsBytes()));}
    private ItemStack decode(JsonElement s){return s==null||s.isJsonNull()?null:ItemStack.deserializeBytes(Base64.getDecoder().decode(s.getAsString()));}
    private void load(Chunk c){
        for(BlockState tile:c.getTileEntities())if(tile instanceof Skull state){
            String raw=state.getPersistentDataContainer().get(stateKey,PersistentDataType.STRING);if(loaded.containsKey(pos(state.getBlock())))continue;
            if(raw==null){
                // A pot placed while the companion was disabled can still
                // retain its item identity in native block-entity components.
                // Recover only positively identified Camp Ovens, never guess
                // from the shared transparent head texture.
                var nativeWorld=((org.bukkit.craftbukkit.CraftWorld)state.getWorld()).getHandle();
                var be=nativeWorld.getBlockEntity(new net.minecraft.core.BlockPos(state.getX(),state.getY(),state.getZ()));
                var custom=be==null?null:be.components().get(DataComponents.CUSTOM_DATA);
                if(custom!=null&&custom.copyTag().getCompoundOrEmpty("farmstead_feast").getStringOr("id","").equals(stationId)){
                    Oven recovered=new Oven(state.getBlock());recovered.original=plugin.item("farmstead_feast:"+stationId);
                    loaded.put(pos(recovered.block),recovered);entities(recovered);save(recovered);
                }
                continue;
            }
            try{
                JsonObject d=JsonParser.parseString(raw).getAsJsonObject();Oven o=new Oven(state.getBlock());JsonArray s=d.getAsJsonArray("items");
                for(int i=0;i<6;i++)o.inventory.setItem(INPUT[i],decode(s.get(i)));o.meal=decode(s.get(6));o.inventory.setItem(CONTAINER,decode(s.get(7)));o.inventory.setItem(OUTPUT,decode(s.get(8)));o.original=decode(d.get("original"));if(fermenting&&s.size()>9)o.inventory.setItem(SECONDARY,decode(s.get(9)));
                o.container=d.get("container").getAsString().isEmpty()?null:containerId(d.get("container").getAsString());o.progress=d.get("progress").getAsInt();o.xp=d.get("xp").getAsDouble();
                if(d.has("used_recipes"))for(var entry:d.getAsJsonObject("used_recipes").entrySet()){int count=entry.getValue().getAsInt();if(count<0)throw new IllegalArgumentException("Negative cooking count");o.usedRecipes.put(entry.getKey(),count);}
                o.handle=d.has("handle")&&d.get("handle").getAsBoolean();
                if(d.has("display"))o.display=UUID.fromString(d.get("display").getAsString());if(d.has("interaction"))o.interaction=UUID.fromString(d.get("interaction").getAsString());
                loaded.put(pos(o.block),o);entities(o);
            }catch(RuntimeException error){plugin.getLogger().log(java.util.logging.Level.SEVERE,"Unable to load Camp Oven at "+pos(state.getBlock())+"; preserving original block data",error);}
        }
    }
    private void destroy(Oven o,boolean dropOven){
        if(o.removed)return;
        o.block.getWorld().playSound(o.block.getLocation(),Sound.BLOCK_LANTERN_BREAK,SoundCategory.BLOCKS,1,.8f);
        if(o.endpoint!=null)o.endpoint.discard();
        // Close first, while the holder still exists, to return cursors safely.
        for(var p:List.copyOf(o.inventory.getViewers()))p.closeInventory();o.removed=true;loaded.remove(pos(o.block));
        plugin.comparatorSources().remove(o.block);
        for(int i:INPUT)drop(o,o.inventory.getItem(i));drop(o,o.inventory.getItem(CONTAINER));drop(o,o.inventory.getItem(OUTPUT));if(fermenting)drop(o,o.inventory.getItem(SECONDARY));
        if(dropOven)drop(o,packed(o));
        for(UUID id:new UUID[]{o.display,o.interaction})if(id!=null){Entity e=o.block.getWorld().getEntity(id);if(e!=null){for(Entity child:List.copyOf(e.getPassengers()))child.remove();e.remove();}}
        int experience=takeExperience(o);if(experience>0)net.minecraft.world.entity.ExperienceOrb.award(((org.bukkit.craftbukkit.CraftWorld)o.block.getWorld()).getHandle(),new net.minecraft.world.phys.Vec3(o.block.getX()+.5,o.block.getY()+.5,o.block.getZ()+.5),experience);
    }
    private ItemStack repair(ItemStack original){
        // SkullMeta round-trips replace texture profiles with an empty player owner.
        var stack=CraftItemStack.asNMSCopy(original);
        stack.set(DataComponents.PROFILE,CraftItemStack.asNMSCopy(plugin.item("farmstead_feast:"+stationId)).get(DataComponents.PROFILE));
        return fermenting?CraftItemStack.asBukkitCopy(stack):preview(CraftItemStack.asBukkitCopy(stack));
    }
    private ItemStack packed(Oven o){
        var pot=repair(empty(o.original)?plugin.item("farmstead_feast:"+stationId):o.original.clone());
        pot.editPersistentDataContainer(pdc->{pdc.remove(mealKey);pdc.remove(containerKey);
            if(!empty(o.meal))pdc.set(mealKey,PersistentDataType.BYTE_ARRAY,o.meal.serializeAsBytes());
            if(o.container!=null)pdc.set(containerKey,PersistentDataType.STRING,o.container);});
        return fermenting?pot:preview(pot);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickBlockEvent e){var o=loaded.get(pos(e.getBlock()));if(o!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),packed(o),e.getTargetSlot());}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent e){var owner=e.getEntity().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var o=owner==null?null:loaded.get(owner);if(o!=null){e.setCancelled(true);Crates.pickItem(e.getPlayer(),packed(o),e.getTargetSlot());}}
    static ItemStack preview(ItemStack original){
        byte[] bytes=original.getPersistentDataContainer().get(new NamespacedKey("farmsteadfeast","camp_oven_meal"),PersistentDataType.BYTE_ARRAY);
        var meal=bytes==null?null:ItemStack.deserializeBytes(bytes);int count=empty(meal)?0:meal.getAmount();
        var stack=CraftItemStack.asNMSCopy(original);var model=stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA,net.minecraft.world.item.component.CustomModelData.EMPTY);
        stack.set(DataComponents.CUSTOM_MODEL_DATA,new net.minecraft.world.item.component.CustomModelData(List.of((float)(count==0?0:Math.min(1+12*count/64,13))),model.flags(),model.strings(),model.colors()));
        stack.set(DataComponents.CONTAINER,count==0?net.minecraft.world.item.component.ItemContainerContents.EMPTY:net.minecraft.world.item.component.ItemContainerContents.fromItems(List.of(CraftItemStack.asNMSCopy(meal))));
        return CraftItemStack.asBukkitCopy(stack);
    }
    private void repairInventory(Player player){
        for(int slot=0;slot<player.getInventory().getSize();slot++){
            var item=player.getInventory().getItem(slot);
            if(!empty(item)&&plugin.isItem(item,"farmstead_feast:"+stationId))player.getInventory().setItem(slot,repair(item));
        }
    }
    @EventHandler public void joined(PlayerJoinEvent event){repairInventory(event.getPlayer());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void place(BlockPlaceEvent e){
        if(!e.canBuild()||!plugin.isItem(e.getItemInHand(),"farmstead_feast:"+stationId))return;
        Oven o=new Oven(e.getBlockPlaced());o.original=repair(one(e.getItemInHand()));var pdc=o.original.getPersistentDataContainer();
        byte[] bytes=pdc.get(mealKey,PersistentDataType.BYTE_ARRAY);if(bytes!=null)o.meal=ItemStack.deserializeBytes(bytes);
        String c=pdc.get(containerKey,PersistentDataType.STRING);if(c!=null)o.container=containerId(c);
        o.original.editPersistentDataContainer(data->{data.remove(mealKey);data.remove(containerKey);});
        if(!fermenting)o.original=preview(o.original);
        loaded.put(pos(o.block),o);entities(o);save(o);
        var advancement=Bukkit.getAdvancement(NamespacedKey.fromString("farmstead_feast:main/place_cooking_pot"));
        if(!fermenting&&advancement!=null)e.getPlayer().getAdvancementProgress(advancement).awardCriteria("cooking_pot");
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void broken(BlockBreakEvent e){Oven o=loaded.get(pos(e.getBlock()));if(o!=null){e.setDropItems(false);destroy(o,e.getPlayer().getGameMode()!=GameMode.CREATIVE);}}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explode(EntityExplodeEvent e){explosion(e.blockList());}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void explodeBlock(BlockExplodeEvent e){explosion(e.blockList());}
    private void explosion(List<Block> blocks){var it=blocks.iterator();while(it.hasNext()){Block b=it.next();Oven o=loaded.get(pos(b));if(o!=null){it.remove();destroy(o,true);b.setType(Material.AIR,false);}}}
    @EventHandler(ignoreCancelled=true) public void piston(BlockPistonExtendEvent e){for(Block b:e.getBlocks())if(loaded.containsKey(pos(b))){e.setCancelled(true);return;}}
    @EventHandler(ignoreCancelled=true) public void piston(BlockPistonRetractEvent e){for(Block b:e.getBlocks())if(loaded.containsKey(pos(b))){e.setCancelled(true);return;}}
    @EventHandler public void chunkLoaded(ChunkLoadEvent e){load(e.getChunk());}
    @EventHandler public void entitiesLoaded(EntitiesLoadEvent e){for(var entity:e.getEntities()){
        var key=entity.getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);var oven=key==null?null:loaded.get(key);
        if(oven!=null&&!entity.getUniqueId().equals(oven.display)&&!entity.getUniqueId().equals(oven.interaction))entity.remove();
    }}
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void chunkUnloaded(ChunkUnloadEvent e){for(Oven o:List.copyOf(loaded.values()))if(o.block.getChunk().equals(e.getChunk())){for(var p:List.copyOf(o.inventory.getViewers()))p.closeInventory();save(o);plugin.comparatorSources().remove(o.block);if(o.endpoint!=null)o.endpoint.discard();loaded.remove(pos(o.block));}}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void entityInteract(PlayerInteractEntityEvent e){
        String key=e.getRightClicked().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);Oven o=key==null?null:loaded.get(key);
        if(o!=null){e.setCancelled(true);open(o,e.getPlayer(),e.getHand());}
    }
    @EventHandler(ignoreCancelled=true) public void attack(io.papermc.paper.event.player.PrePlayerAttackEntityEvent e){
        String key=e.getAttacked().getPersistentDataContainer().get(ownerKey,PersistentDataType.STRING);Oven o=key==null?null:loaded.get(key);
        if(o!=null){e.setCancelled(true);e.getPlayer().breakBlock(o.block);}
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=false) public void blockInteract(PlayerInteractEvent e){
        if(e.getAction()!=org.bukkit.event.block.Action.RIGHT_CLICK_BLOCK||e.getClickedBlock()==null||e.useInteractedBlock()==Event.Result.DENY)return;
        Oven o=loaded.get(pos(e.getClickedBlock()));if(o!=null){e.setCancelled(true);open(o,e.getPlayer(),e.getHand());}
    }
    private void open(Oven o,Player p,EquipmentSlot hand){
        ItemStack held=p.getInventory().getItem(hand);
        if(!fermenting&&p.isSneaking()&&empty(held)){
            o.handle=!o.handle;entities(o);save(o);o.block.getWorld().playSound(o.block.getLocation(),Sound.BLOCK_LANTERN_PLACE,SoundCategory.BLOCKS,.7f,1);return;
        }
        if(!empty(o.meal)&&o.container!=null&&!empty(held)&&plugin.isItem(held,o.container)){
            ItemStack result=one(o.meal);o.meal.subtract(1);if(empty(o.meal))o.meal=null;
            // FD held serving consumes a container even in creative.
            held.subtract(1);p.getInventory().setItem(hand,empty(held)?null:held);
            for(var left:p.getInventory().addItem(result).values())p.getWorld().dropItem(p.getLocation(),left);effects(o,p);save(o);return;
        }
        p.openInventory(o.inventory);
        render(o,p);
    }
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void click(InventoryClickEvent e){
        if(!(e.getView().getTopInventory().getHolder() instanceof CampOvens.Oven o)||o.runtime!=this)return;
        int slot=e.getRawSlot();
        if(e.getClick()==ClickType.DOUBLE_CLICK){e.setCancelled(true);return;}
        if(slot<27&&slot>=0){
            if(slot==OUTPUT||(fermenting&&slot==SECONDARY)){
                if(e.getAction()!=InventoryAction.PICKUP_ALL&&e.getAction()!=InventoryAction.PICKUP_HALF&&e.getAction()!=InventoryAction.PICKUP_ONE&&e.getAction()!=InventoryAction.PICKUP_SOME&&e.getAction()!=InventoryAction.MOVE_TO_OTHER_INVENTORY){e.setCancelled(true);return;}
                Bukkit.getScheduler().runTask(plugin,()->{effects(o,(Player)e.getWhoClicked());save(o);});return;
            }
            if(!input(slot)&&slot!=CONTAINER){e.setCancelled(true);return;}
        }else if(e.isShiftClick()){
            e.setCancelled(true);ItemStack s=e.getCurrentItem();if(empty(s))return;
            int remaining=s.getAmount();
            int[] targets=(s.getType()==Material.BOWL||s.getType()==Material.GLASS_BOTTLE||recipes.stream().anyMatch(r->r.container()!=null&&plugin.isItem(s,r.container())))?new int[]{CONTAINER}:INPUT;
            for(int target:targets)remaining=insert(o.inventory,target,s,remaining);
            if(remaining!=s.getAmount()){s.setAmount(remaining);e.setCurrentItem(remaining==0?null:s);save(o);}return;
        }
        Bukkit.getScheduler().runTask(plugin,()->save(o));
    }
    @EventHandler(ignoreCancelled=true) public void drag(InventoryDragEvent e){if(e.getView().getTopInventory().getHolder() instanceof CampOvens.Oven o&&o.runtime==this){for(int i:e.getRawSlots())if(i<27&&!input(i)&&i!=CONTAINER){e.setCancelled(true);return;}Bukkit.getScheduler().runTask(plugin,()->save(o));}}
    @EventHandler public void closed(InventoryCloseEvent e){if(e.getInventory().getHolder() instanceof CampOvens.Oven o&&o.runtime==this)save(o);}
    private int insert(Inventory inv,int slot,ItemStack s,int amount){ItemStack old=inv.getItem(slot);if(!empty(old)&&!old.isSimilar(s))return amount;int used=Math.min(amount,s.getMaxStackSize()-(empty(old)?0:old.getAmount()));if(used<=0)return amount;if(empty(old)){old=s.clone();old.setAmount(used);}else old.setAmount(old.getAmount()+used);inv.setItem(slot,old);return amount-used;}
}
