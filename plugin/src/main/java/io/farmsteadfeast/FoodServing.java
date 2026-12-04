package io.farmsteadfeast;

import java.util.List;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.*;
import net.minecraft.world.item.crafting.display.RecipeDisplay;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.craftbukkit.CraftServer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.persistence.PersistentDataType;

/** FD's dynamic pot/container recipe, using native crafting consumption and remainders. */
final class FoodServing extends ShapelessRecipe {
    private final FarmsteadFeast plugin;
    private final NamespacedKey mealKey,containerKey;
    private record Serving(int slot,org.bukkit.inventory.ItemStack pot,org.bukkit.inventory.ItemStack meal) {}
    private FoodServing(FarmsteadFeast plugin){
        super(new Recipe.CommonInfo(false),new CraftingRecipe.CraftingBookInfo(CraftingBookCategory.MISC,""),
            new ItemStackTemplate(Items.BOWL),List.of(Ingredient.of(Items.PLAYER_HEAD),Ingredient.of(Items.BOWL)));
        this.plugin=plugin;mealKey=new NamespacedKey(plugin,"camp_oven_meal");containerKey=new NamespacedKey(plugin,"camp_oven_container");
    }
    static NamespacedKey install(FarmsteadFeast plugin){
        var id=NamespacedKey.fromString("farmstead_feast:food_serving");
        var key=ResourceKey.<Recipe<?>>create(Registries.RECIPE,Identifier.parse(id.toString()));
        ((CraftServer)Bukkit.getServer()).getServer().getRecipeManager().addRecipe(new RecipeHolder<>(key,new FoodServing(plugin)));
        return id;
    }
    private Serving serving(CraftingInput input){
        int slot=-1;org.bukkit.inventory.ItemStack pot=null;ItemStack container=ItemStack.EMPTY;
        for(int i=0;i<input.size();i++){
            var stack=input.getItem(i);if(stack.isEmpty())continue;
            var candidate=CraftItemStack.asBukkitMirror(stack);
            if(plugin.isItem(candidate,"farmstead_feast:camp_oven")){
                if(pot!=null)return null;pot=candidate;slot=i;
            }else{if(!container.isEmpty())return null;container=stack;}
        }
        if(pot==null||container.isEmpty())return null;
        var data=pot.getPersistentDataContainer();var bytes=data.get(mealKey,PersistentDataType.BYTE_ARRAY);var material=data.get(containerKey,PersistentDataType.STRING);
        if(bytes==null||material==null)return null;
        try{
            var meal=org.bukkit.inventory.ItemStack.deserializeBytes(bytes);var expected=CampOvens.containerId(material);
            if(meal.isEmpty()||expected==null||!plugin.isItem(CraftItemStack.asBukkitMirror(container),expected))return null;
            return new Serving(slot,pot,meal);
        }catch(RuntimeException invalidSavedMeal){return null;}
    }
    @Override public boolean matches(CraftingInput input,net.minecraft.world.level.Level level){return serving(input)!=null;}
    @Override public ItemStack assemble(CraftingInput input){var state=serving(input);return state==null?ItemStack.EMPTY:CraftItemStack.asNMSCopy(state.meal().asOne());}
    @Override public NonNullList<ItemStack> getRemainingItems(CraftingInput input){
        var remaining=CraftingRecipe.defaultCraftingReminder(input);var state=serving(input);if(state==null)return remaining;
        var pot=state.pot().asOne();var meal=state.meal().clone();meal.subtract(1);
        pot.editPersistentDataContainer(data->{if(meal.isEmpty())data.remove(mealKey);else data.set(mealKey,PersistentDataType.BYTE_ARRAY,meal.serializeAsBytes());});
        remaining.set(state.slot(),CraftItemStack.asNMSCopy(CampOvens.preview(pot)));return remaining;
    }
    @Override public boolean isSpecial(){return true;}
    @Override protected PlacementInfo createPlacementInfo(){return PlacementInfo.NOT_PLACEABLE;}
    @Override public List<RecipeDisplay> display(){return List.of();}
}
