<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Language\Text;
use Joomla\CMS\Router\Route;
use Joomla\CMS\HTML\HTMLHelper;

HTMLHelper::_('behavior.formvalidator');
?>
<div class="com-mipetition-form">
    <h2>Contact Your Michigan Representative</h2>
    
    <form action="<?php echo Route::_('index.php?option=com_mipetition&task=send.submit'); ?>" method="post" class="form-validate">
        <div class="mb-3">
            <label for="name" class="form-label"><?php echo Text::_('COM_MIPETITION_NAME'); ?> *</label>
            <input type="text" name="name" id="name" class="form-control required" required />
        </div>
        
        <div class="mb-3">
            <label for="email" class="form-label"><?php echo Text::_('COM_MIPETITION_EMAIL'); ?> *</label>
            <input type="email" name="email" id="email" class="form-control validate-email required" required />
        </div>
        
        <div class="mb-3">
            <label for="address" class="form-label"><?php echo Text::_('COM_MIPETITION_ADDRESS'); ?></label>
            <input type="text" name="address" id="address" class="form-control" />
        </div>
        
        <div class="mb-3">
            <label for="city" class="form-label"><?php echo Text::_('COM_MIPETITION_CITY'); ?></label>
            <input type="text" name="city" id="city" class="form-control" />
        </div>
        
        <div class="mb-3">
            <label for="zip" class="form-label"><?php echo Text::_('COM_MIPETITION_ZIP'); ?></label>
            <input type="text" name="zip" id="zip" class="form-control" />
        </div>
        
        <div class="mb-3">
            <label for="recipient" class="form-label"><?php echo Text::_('COM_MIPETITION_RECIPIENT'); ?> *</label>
            <select name="recipient" id="recipient" class="form-select required" required>
                <option value="">Select a Representative</option>
                <?php foreach ($this->recipients as $recipient) : ?>
                    <option value="<?php echo (int) $recipient->id; ?>">
                        <?php echo htmlspecialchars($recipient->name . ' (' . $recipient->chamber . ' District ' . $recipient->district . ')'); ?>
                    </option>
                <?php endforeach; ?>
            </select>
        </div>
        
        <div class="mb-3">
            <label for="message" class="form-label"><?php echo Text::_('COM_MIPETITION_MESSAGE'); ?></label>
            <textarea name="message" id="message" class="form-control" rows="5" placeholder="Enter your message to the representative..."></textarea>
        </div>
        
        <button type="submit" class="btn btn-primary"><?php echo Text::_('COM_MIPETITION_SEND'); ?></button>
        
        <?php echo HTMLHelper::_('form.token'); ?>
    </form>
</div>
