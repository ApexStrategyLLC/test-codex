<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Language\Text;
?>
<table class="table">
    <thead>
        <tr>
            <th><?php echo Text::_('COM_MIPETITION_NAME'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_EMAIL'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_CREATED'); ?></th>
        </tr>
    </thead>
    <tbody>
    <?php foreach ($this->items as $item) : ?>
        <tr>
            <td><?php echo htmlspecialchars($item->name); ?></td>
            <td><?php echo htmlspecialchars($item->email); ?></td>
            <td><?php echo $item->created; ?></td>
        </tr>
    <?php endforeach; ?>
    </tbody>
</table>
